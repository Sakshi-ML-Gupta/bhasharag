
import gc
import logging
import re
import traceback
from pathlib import Path
from typing import List, Optional

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from IndicTransToolkit import IndicProcessor

try:
    import fasttext
    FASTTEXT_AVAILABLE = True
except ImportError:
    fasttext = None
    FASTTEXT_AVAILABLE = False


logger = logging.getLogger(__name__)


# FLORES-200 language codes.
LANG_CODE_MAP = {
    "as": "asm_Beng",
    "bn": "ben_Beng",
    "brx": "brx_Deva",
    "doi": "doi_Deva",
    "en": "eng_Latn",
    "gom": "gom_Deva",
    "gu": "guj_Gujr",
    "hi": "hin_Deva",
    "kn": "kan_Knda",
    "ks": "kas_Arab",
    "mai": "mai_Deva",
    "ml": "mal_Mlym",
    "mr": "mar_Deva",
    "mni": "mni_Beng",
    "ne": "npi_Deva",
    "or": "ory_Orya",
    "pa": "pan_Guru",
    "sa": "san_Deva",
    "sat": "sat_Olck",
    "sd": "snd_Arab",
    "ta": "tam_Taml",
    "te": "tel_Telu",
    "ur": "urd_Arab",
}

FLORES_TO_ISO = {
    value: key for key, value in LANG_CODE_MAP.items()
}

REFUSAL_EN = "Information not located in document archives."

# Supports the citation formats used by the RAG application.
CITATION_RE = re.compile(
    r"\(\s*Page\s+\d+\s*\)|\[\s*Page\s+\d+\s*\]",
    flags=re.IGNORECASE,
)

INDIC_EN_MODEL = "ai4bharat/indictrans2-indic-en-dist-200M"
EN_INDIC_MODEL = "ai4bharat/indictrans2-en-indic-dist-200M"


class IndicTranslator:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        logger.info(
            "[IndicTranslator] Device selected: %s",
            self.device,
        )

        self.processor = IndicProcessor(inference=True)

        # Load only the translation direction currently needed.
        self.active_direction = None
        self.active_tokenizer = None
        self.active_model = None

        # Cache translated refusal messages.
        self._refusal_cache = {
            "en": REFUSAL_EN,
        }

        self.lid_models = self._load_lid_models()

        logger.info(
            "[IndicTranslator] Initialized. Translation models will load on demand."
        )

    # --------------------------------------------------
    # IndicLID loading
    # --------------------------------------------------


    
    def _load_lid_models(self):
        """Load native-script and Roman-script IndicLID models."""

        models = {
            "native": None,
            "roman": None,
        }

        if not FASTTEXT_AVAILABLE:
            logger.warning(
                "[IndicTranslator] fasttext is unavailable. "
                "IndicLID automatic detection is disabled."
            )
            return models

        base_dir = Path(__file__).resolve().parent.parent

        model_paths = {
            "native": [
                base_dir / "IndicLID" / "models" / "native"
                / "indiclid-ftn" / "model_baseline_roman.bin",
                base_dir / "IndicLID" / "models" / "native"
                / "indiclid-ftn" / "model_baseline_native.bin",
                base_dir / "IndicLID" / "models" / "model_baseline_native.bin",
            ],
            "roman": [
                base_dir / "IndicLID" / "models" / "roman"
                / "indiclid-ftr" / "model_baseline_roman.bin",
                base_dir / "IndicLID" / "models" / "model_baseline_roman.bin",
            ],
        }

        for kind, paths in model_paths.items():
            for path in paths:
                if not path.is_file():
                    logger.warning(
                        "[IndicTranslator] %s model file not found: %s",
                        kind,
                        path,
                    )
                    continue

                try:
                    models[kind] = fasttext.load_model(str(path))

                    logger.info(
                        "[IndicTranslator] Loaded %s IndicLID model: %s",
                        kind,
                        path,
                    )
                    break

                except Exception:
                    logger.exception(
                        "[IndicTranslator] Failed to load %s model: %s",
                        kind,
                        path,
                    )

        if models["native"] is None:
            logger.error("[IndicTranslator] Native model was not loaded.")

        if models["roman"] is None:
            logger.error("[IndicTranslator] Roman model was not loaded.")

        return models


    # --------------------------------------------------
    # Language-code handling
    # --------------------------------------------------

    @staticmethod
    def _resolve_language_code(language: str) -> str:
        """Accept either ISO codes or FLORES language codes."""

        if not language:
            raise ValueError("Language code cannot be empty.")

        language = language.strip()

        if language in LANG_CODE_MAP:
            return LANG_CODE_MAP[language]

        if language in FLORES_TO_ISO:
            return language

        raise ValueError(
            f"Unsupported language code: {language}"
        )

    # --------------------------------------------------
    # Language detection
    # --------------------------------------------------





    @staticmethod
    def _has_latin_script(text: str) -> bool:
        """
        Determine the dominant writing script.

        Mixed Marathi/English or Hindi/English queries should
        use the native model when Indic-script letters dominate.
        Romanized Indian-language queries should use the Roman model.
        """
        import unicodedata

        latin_count = 0
        non_latin_count = 0

        for char in text:
            if not char.isalpha():
                continue

            char_name = unicodedata.name(char, "")

            if "LATIN" in char_name:
                latin_count += 1
            else:
                non_latin_count += 1

        return latin_count > non_latin_count    


    @staticmethod
    def _label_to_iso(label: str) -> Optional[str]:
        """Convert IndicLID labels into application language codes."""

        label = label.replace("__label__", "").strip()

        model_aliases = {
            "nep_Deva": "ne",
            "kok_Deva": "gom",
            "ori_Orya": "or",
            "mni_Meti": "mni",
            "tam_Tamil": "ta",
        }

        if label in model_aliases:
            return model_aliases[label]

        if label in FLORES_TO_ISO:
            return FLORES_TO_ISO[label]

        if label in LANG_CODE_MAP:
            return label

        lowered = label.lower()

        for iso, flores in LANG_CODE_MAP.items():
            if lowered == iso.lower() or lowered == flores.lower():
                return iso

        return None    

    
    def detect_language(self, text: str) -> str:
        """
            Detect all supported Indian languages and English.

            Native-script text uses the native IndicLID model.
            Romanized text uses the Roman IndicLID model.
        """

        if not text or not text.strip():
            return "en"

        cleaned = text.replace("\n", " ").strip()

        models = getattr(self, "lid_models", {}) or {}

    # Select the model according to the writing system.
        model_kind = (
            "roman" if self._has_latin_script(cleaned) else "native"
        )

        selected_model = models.get(model_kind)

    # Try the selected IndicLID model.
        if selected_model is not None:
            try:
                labels, scores = selected_model.predict(
                    cleaned,
                    k=1,
                )

                label = labels[0]
                confidence = float(scores[0])
                detected = self._label_to_iso(label)

                logger.info(
                    "[LID] model=%s label=%s confidence=%.3f",
                    model_kind,
                    label,
                    confidence,
                )

                if detected and confidence >= 0.40:
                    return detected

            except Exception:
                logger.exception(
                    "[LID] Prediction failed using %s model.",
                    model_kind,
                )

    # Try the other model if the preferred model is unavailable
    # or produces a low-confidence / unsupported prediction.
        fallback_kind = (
            "native" if model_kind == "roman" else "roman"
        )
        fallback_model = models.get(fallback_kind)

        if fallback_model is not None:
            try:
                labels, scores = fallback_model.predict(
                    cleaned,
                    k=1,
                )

                label = labels[0]
                confidence = float(scores[0])
                detected = self._label_to_iso(label)

                logger.info(
                    "[LID] fallback_model=%s label=%s confidence=%.3f",
                    fallback_kind,
                    label,
                    confidence,
                )

                if detected and confidence >= 0.40:
                    return detected

            except Exception:
                logger.exception(
                    "[LID] Fallback prediction failed."
                )

    # Script fallback: only reliable for scripts that identify
    # a language sufficiently well.
        for char in cleaned:
            code = ord(char)

            if 0x0980 <= code <= 0x09FF:
                return "bn"

            if 0x0A00 <= code <= 0x0A7F:
                return "pa"

            if 0x0A80 <= code <= 0x0AFF:
                return "gu"

            if 0x0B00 <= code <= 0x0B7F:
                return "or"

            if 0x0B80 <= code <= 0x0BFF:
                return "ta"

            if 0x0C00 <= code <= 0x0C7F:
                return "te"

            if 0x0C80 <= code <= 0x0CFF:
                return "kn"

            if 0x0D00 <= code <= 0x0D7F:
                return "ml"

            if 0x0600 <= code <= 0x06FF:
            # Arabic-derived script may be Urdu or Sindhi.
            # IndicLID is needed to distinguish them reliably.
                return "ur"

            if 0xABC0 <= code <= 0xABFF:
                return "mni"

            if 0x1C50 <= code <= 0x1C7F:
                return "sat"

    # Devanagari is shared by several supported languages.
    # Hindi is only a fallback, not a reliable identification.
        if self._is_devanagari(cleaned):
            return "hi"

        return "en"

    # --------------------------------------------------
    # Translation model loading
    # --------------------------------------------------

    def _load_direction(self, direction: str):
        """
        Load only one model direction at a time.

        indic_to_en: Indic language -> English
        en_to_indic: English -> Indic language
        """

        if direction == self.active_direction:
            return

        if direction not in {"indic_to_en", "en_to_indic"}:
            raise ValueError(
                f"Unsupported translation direction: {direction}"
            )

        # Release the previously loaded model before loading another.
        self.active_model = None
        self.active_tokenizer = None

        gc.collect()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        if direction == "indic_to_en":
            model_name = INDIC_EN_MODEL
        else:
            model_name = EN_INDIC_MODEL

        logger.info(
            "[IndicTranslator] Loading translation model: %s",
            model_name,
        )

        tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True,
        )

        model = AutoModelForSeq2SeqLM.from_pretrained(
            model_name,
            trust_remote_code=True,
        )

        model = model.to(self.device)
        model.eval()

        self.active_tokenizer = tokenizer
        self.active_model = model
        self.active_direction = direction

        logger.info(
            "[IndicTranslator] Model ready: %s",
            model_name,
        )

    # --------------------------------------------------
    # Core translation
    # --------------------------------------------------

    @torch.inference_mode()
    def _translate_batch(
        self,
        texts: List[str],
        src_flores: str,
        tgt_flores: str,
    ) -> List[str]:

        if not texts:
            return []

        is_indic_to_en = src_flores != "eng_Latn"

        direction = (
            "indic_to_en"
            if is_indic_to_en
            else "en_to_indic"
        )

        self._load_direction(direction)

        batch = self.processor.preprocess_batch(
            texts,
            src_lang=src_flores,
            tgt_lang=tgt_flores,
        )

        inputs = self.active_tokenizer(
            batch,
            truncation=True,
            padding="longest",
            max_length=512,
            return_tensors="pt",
        ).to(self.device)

        outputs = self.active_model.generate(
            **inputs,
            num_beams=5,
            min_length=0,
            max_length=512,
            num_return_sequences=1,
            use_cache=False,
        )

        decoded = self.active_tokenizer.batch_decode(
            outputs,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True,
        )

        return self.processor.postprocess_batch(
            decoded,
            lang=tgt_flores,
        )

    # --------------------------------------------------
    # Citation protection
    # --------------------------------------------------

    def _protect_citations(self, text: str):
        placeholders = {}

        def replace(match):
            key = f"ZXQCITATION{len(placeholders):04d}QXZ"
            placeholders[key] = match.group(0)
            return key

        protected_text = CITATION_RE.sub(replace, text)

        return protected_text, placeholders

    @staticmethod
    def _restore_citations(text: str, placeholders: dict) -> str:
        for key, original_citation in placeholders.items():
            text = re.sub(
                re.escape(key),
                lambda _: original_citation,
                text,
                flags=re.IGNORECASE,
            )

        return text

    # --------------------------------------------------
    # Text chunking
    # --------------------------------------------------

    @staticmethod
    def _split_text(text: str, max_chars: int = 700) -> List[str]:
        """
        Split long text into manageable pieces.

        This reduces the risk of silently truncating long answers
        at the tokenizer's maximum input length.
        """

        if len(text) <= max_chars:
            return [text]

        sentences = re.split(
            r"(?<=[.!?।])\s+",
            text,
        )

        chunks = []
        current = ""

        for sentence in sentences:
            if len(sentence) > max_chars:
                if current.strip():
                    chunks.append(current)
                    current = ""

                words = sentence.split()

                part = ""
                for word in words:
                    candidate = (
                        f"{part} {word}".strip()
                    )

                    if len(candidate) > max_chars and part:
                        chunks.append(part)
                        part = word
                    else:
                        part = candidate

                if part:
                    current = part

                continue

            candidate = (
                f"{current} {sentence}".strip()
            )

            if len(candidate) > max_chars and current:
                chunks.append(current)
                current = sentence
            else:
                current = candidate

        if current.strip():
            chunks.append(current)

        return chunks

    # --------------------------------------------------
    # Public translation method
    # --------------------------------------------------

    def translate(
        self,
        text: str,
        src_lang: str = "auto",
        tgt_lang: Optional[str] = None,
        protect_citations: bool = False,
        target_lang: Optional[str] = None,
    ) -> str:
        """
        Translate text between supported Indic languages and English.

        Both tgt_lang and target_lang are accepted for compatibility
        with existing application calls.
        """

        if not text or not text.strip():
            return text

        # Support both keyword names used in the project.
        if tgt_lang and target_lang and tgt_lang != target_lang:
            raise ValueError(
                "Provide either tgt_lang or target_lang, "
                "or provide the same value for both."
            )

        destination = tgt_lang or target_lang

        if not destination:
            raise ValueError(
                "A target language is required."
            )

        # Resolve automatic source language detection.
        if not src_lang or src_lang == "auto":
            src_lang = self.detect_language(text)

        src_flores = self._resolve_language_code(src_lang)
        tgt_flores = self._resolve_language_code(destination)

        if src_flores == tgt_flores:
            return text

        logger.info(
            "[TRANSLATE] %s -> %s | characters=%d",
            src_lang,
            destination,
            len(text),
        )

        # Cache the translated refusal message.
        if (
            text.strip() == REFUSAL_EN
            and src_flores == "eng_Latn"
            and destination != "en"
        ):
            if destination in self._refusal_cache:
                return self._refusal_cache[destination]

        working_text = text
        placeholders = {}

        if protect_citations:
            working_text, placeholders = self._protect_citations(
                working_text
            )

        try:
            chunks = self._split_text(working_text)

            translated_chunks = []

            for chunk in chunks:
    # Indic -> Indic: translate through English.
                if (
                    src_flores != "eng_Latn"
                    and tgt_flores != "eng_Latn"
                ):
                    intermediate = self._translate_batch(
                        [chunk],
                        src_flores,
                        "eng_Latn",
                    )

                    if not intermediate:
                        translated_chunks.append(chunk)
                        continue

                    translated = self._translate_batch(
                        [intermediate[0]],
                        "eng_Latn",
                        tgt_flores,
                    )

                else:
                    translated = self._translate_batch(
                        [chunk],
                        src_flores,
                        tgt_flores,
                    )

                translated_chunks.append(
                    translated[0] if translated else chunk
                )
            result = " ".join(
                part.strip()
                for part in translated_chunks
                if part.strip()
            )

            if protect_citations and placeholders:
                result = self._restore_citations(
                    result,
                    placeholders,
                )

            if text.strip() == REFUSAL_EN:
                self._refusal_cache[destination] = result

            return result

        except Exception as error:
            logger.error(
                "[TRANSLATE-FAIL] %s -> %s: %s",
                src_lang,
                destination,
                error,
            )
            traceback.print_exc()

            # Preserve the original text rather than returning
            # an empty or partially translated answer.
            return text

    # --------------------------------------------------
    # Script helpers
    # --------------------------------------------------

    @staticmethod
    def _is_devanagari(text: str) -> bool:
        return any(
            0x0900 <= ord(character) <= 0x097F
            for character in text
        )

    @staticmethod
    def _is_bengali_script(text: str) -> bool:
        return any(
            0x0980 <= ord(character) <= 0x09FF
            for character in text
        )

    @staticmethod
    def _is_arabic_script(text: str) -> bool:
        return any(
            0x0600 <= ord(character) <= 0x06FF
            for character in text
        )
