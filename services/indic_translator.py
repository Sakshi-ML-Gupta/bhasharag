
import gc
import hashlib
import logging
import re
import time
import traceback
from collections import OrderedDict
from pathlib import Path
from typing import Dict, Any, List, Optional

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from IndicTransToolkit import IndicProcessor
from services.language_config import (
    LANGUAGE_REGISTRY,
    UNIQUE_SCRIPT_TO_ISO,
    inspect_scripts,
    resolve_language_alias,
)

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
    CACHE_MAX_SIZE = 1024
    CACHE_TTL_SEC = 3600

    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        logger.info(
            "[IndicTranslator] Device selected: %s",
            self.device,
        )

        # Lazy-init IndicProcessor so startup/detection does not pay translation init cost unnecessarily
        self._processor = None

        # Load only the translation direction currently needed.
        self.active_direction = None
        self.active_tokenizer = None
        self.active_model = None

        # Bounded LRU+TTL translation cache: key -> (translated_text, timestamp)
        self._translation_cache: OrderedDict[str, tuple[str, float]] = OrderedDict()
        self._refusal_cache = {
            "en": REFUSAL_EN,
        }

        self.lid_models = self._load_lid_models()

        logger.info(
            "[IndicTranslator] Initialized. Translation models will load on demand."
        )

    @property
    def processor(self):
        if self._processor is None:
            self._processor = IndicProcessor(inference=True)
        return self._processor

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
        """Accept ISO codes, aliases, or FLORES language codes."""
        if not language:
            raise ValueError("Language code cannot be empty.")

        raw = language.strip()
        canonical = resolve_language_alias(raw)
        if canonical and canonical in LANG_CODE_MAP:
            return LANG_CODE_MAP[canonical]

        if raw in LANG_CODE_MAP:
            return LANG_CODE_MAP[raw]

        if raw in FLORES_TO_ISO:
            return raw

        raise ValueError(f"Unsupported language code: {language}")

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

    
    # Romanized Indic function-word cues for code-mixed technical queries
    _ROMAN_HI_MARKERS = {"kya", "kaise", "kaisa", "kaisi", "hai", "hain", "mein", "nahi", "nahin", "kahan", "kaun", "kyun", "kyon", "ka", "ke", "ki", "ko", "aur", "par", "se", "batao", "samjhao"}
    _ROMAN_MR_MARKERS = {"madhe", "ahe", "aahe", "kasa", "kashi", "kase", "kay", "kaay", "kon", "kuthe", "kothe", "mhanje", "ani", "pan", "sanga", "spashta", "tyat", "yacha"}

    def detect_language_detailed(self, text: str) -> Dict[str, Any]:
        """
        Detect input language, script, confidence, and ambiguity without LLM calls.
        Preserves distinct Indic languages (Bodo, Dogri, Konkani, Kashmiri, Maithili, etc.).
        """
        if not text or not text.strip():
            return {"language": "en", "script": "Latin", "confidence": 0.0, "ambiguous": True, "method": "empty_fallback"}

        # Strip code blocks, inline code, URLs, and route paths so technical tokens do not skew LID
        cleaned = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
        cleaned = re.sub(r"`[^`]+`", " ", cleaned)
        cleaned = re.sub(r"https?://\S+|/[a-zA-Z0-9_/\-]+", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned:
            return {"language": "en", "script": "Latin", "confidence": 0.5, "ambiguous": True, "method": "code_only_fallback"}

        script_info = inspect_scripts(cleaned)
        counts = script_info["counts"]
        total_alpha = max(1, script_info["total_alpha"])
        models = getattr(self, "lid_models", {}) or {}
        indic_scripts_present = [s for s, c in counts.items() if s != "Latn" and c >= 3]
        is_mixed_script = len(indic_scripts_present) >= 2

        # 1. Deterministic script-unique detection (if >= 2 chars or >= 15% of alpha)
        for sname, iso in UNIQUE_SCRIPT_TO_ISO.items():
            if counts.get(sname, 0) >= 2 and (counts[sname] / total_alpha >= 0.15 or counts[sname] >= 4):
                return {"language": iso, "script": "Native", "confidence": 1.0, "ambiguous": False, "mixed_script": is_mixed_script, "method": f"unicode_{sname}"}

        # 2-4. Shared Indic scripts (pick the dominant shared script so minor mixed-script loanwords don't hijack)
        shared_candidates = [(s, counts.get(s, 0)) for s in ("Deva", "Beng", "Arab")]
        dom_shared, dom_count = max(shared_candidates, key=lambda x: x[1])

        def _filter_to_script(text_in: str, target_script: str) -> str:
            if not is_mixed_script:
                return text_in
            from services.language_config import SCRIPT_RANGES
            lo, hi = SCRIPT_RANGES[target_script]
            kept = [w for w in text_in.split() if any(lo <= ord(ch) <= hi for ch in w)]
            return " ".join(kept) if kept else text_in

        if dom_shared == "Beng" and dom_count >= 2 and (dom_count / total_alpha >= 0.15 or dom_count >= 4):
            lid_input = _filter_to_script(cleaned, "Beng")
            if any(ch in lid_input for ch in ("ৰ", "ৱ")):
                return {"language": "as", "script": "Native", "confidence": 0.98, "ambiguous": False, "mixed_script": is_mixed_script, "method": "unicode_as_char"}
            native_model = models.get("native")
            if native_model is not None:
                try:
                    labels, scores = native_model.predict(lid_input, k=2)
                    top_iso = self._label_to_iso(labels[0])
                    conf = float(scores[0])
                    margin = conf - float(scores[1]) if len(scores) > 1 else conf
                    if top_iso in ("as", "bn", "mni") and conf >= 0.45:
                        return {"language": top_iso, "script": "Native", "confidence": round(conf, 4), "ambiguous": conf < 0.60 and margin < 0.15, "mixed_script": is_mixed_script, "method": "indiclid_ftn"}
                except Exception:
                    logger.exception("[LID] Native Bengali-Assamese prediction failed.")
            return {"language": "bn", "script": "Native", "confidence": 0.5, "ambiguous": True, "mixed_script": is_mixed_script, "method": "script_beng_fallback"}

        if dom_shared == "Arab" and dom_count >= 2 and (dom_count / total_alpha >= 0.15 or dom_count >= 4):
            lid_input = _filter_to_script(cleaned, "Arab")
            if any(ch in lid_input for ch in ("ٛ", "ٲ", "ؠ", "ۄ", "ۆ", "ێ", "ࢷ")):
                return {"language": "ks", "script": "Native", "confidence": 0.95, "ambiguous": False, "mixed_script": is_mixed_script, "method": "unicode_ks_char"}
            if any(ch in lid_input for ch in ("ٻ", "ڀ", "ٿ", "ٽ", "ڄ", "ڇ", "ڊ", "ڍ", "ڌ", "ڏ", "ڙ", "ڦ", "ڪ", "ڳ", "ڱ", "ڻ")):
                return {"language": "sd", "script": "Native", "confidence": 0.95, "ambiguous": False, "mixed_script": is_mixed_script, "method": "unicode_sd_char"}
            native_model = models.get("native")
            if native_model is not None:
                try:
                    labels, scores = native_model.predict(lid_input, k=2)
                    top_iso = self._label_to_iso(labels[0])
                    conf = float(scores[0])
                    margin = conf - float(scores[1]) if len(scores) > 1 else conf
                    if top_iso in ("ur", "ks", "sd") and conf >= 0.45:
                        return {"language": top_iso, "script": "Native", "confidence": round(conf, 4), "ambiguous": conf < 0.60 and margin < 0.15, "mixed_script": is_mixed_script, "method": "indiclid_ftn"}
                except Exception:
                    logger.exception("[LID] Native Perso-Arabic prediction failed.")
            return {"language": "ur", "script": "Native", "confidence": 0.5, "ambiguous": True, "mixed_script": is_mixed_script, "method": "script_arab_fallback"}

        if dom_shared == "Deva" and dom_count >= 2 and (dom_count / total_alpha >= 0.15 or dom_count >= 4):
            lid_input = _filter_to_script(cleaned, "Deva")
            native_model = models.get("native")
            if native_model is not None:
                try:
                    labels, scores = native_model.predict(lid_input, k=2)
                    top_iso = self._label_to_iso(labels[0])
                    conf = float(scores[0])
                    margin = conf - float(scores[1]) if len(scores) > 1 else conf
                    logger.info("[LID] model=native label=%s confidence=%.3f", labels[0], conf)
                    if top_iso in ("hi", "mr", "ne", "sa", "mai", "brx", "doi", "gom", "ks") and conf >= 0.45:
                        return {
                            "language": top_iso,
                            "script": "Native",
                            "confidence": round(conf, 4),
                            "ambiguous": conf < 0.60 and margin < 0.15,
                            "mixed_script": is_mixed_script,
                            "method": "indiclid_ftn",
                        }
                except Exception:
                    logger.exception("[LID] Native Devanagari prediction failed.")
            return {"language": "hi", "script": "Native", "confidence": 0.4, "ambiguous": True, "mixed_script": is_mixed_script, "method": "script_deva_fallback"}

        # 5. Latin script (English or Romanized Indic / Code-mixed)
        words = re.findall(r"[a-zA-Z]+", cleaned.lower())
        word_set = set(words)
        mr_hits = len(word_set & self._ROMAN_MR_MARKERS)
        hi_hits = len(word_set & self._ROMAN_HI_MARKERS)

        roman_model = models.get("roman")
        top_iso, conf, margin = "en", 0.0, 0.0
        if roman_model is not None:
            try:
                labels, scores = roman_model.predict(cleaned, k=2)
                top_iso = self._label_to_iso(labels[0]) or "en"
                conf = float(scores[0])
                margin = conf - float(scores[1]) if len(scores) > 1 else conf
                logger.info("[LID] model=roman label=%s confidence=%.3f", labels[0], conf)
            except Exception:
                logger.exception("[LID] Roman prediction failed.")

        # Code-mixed Romanized Marathi/Hindi with English technical terms
        if mr_hits >= 2 or (mr_hits >= 1 and top_iso == "mr"):
            return {"language": "mr", "script": "Latin", "confidence": max(0.75, round(conf, 4)), "ambiguous": False, "method": "roman_marker_mr"}
        if hi_hits >= 2 or (hi_hits >= 1 and top_iso in ("hi", "pa", "ur")):
            return {"language": "hi", "script": "Latin", "confidence": max(0.75, round(conf, 4)), "ambiguous": False, "method": "roman_marker_hi"}

        if top_iso == "en":
            is_short_ambig = len(words) <= 1 or len(cleaned) <= 3 or (len(words) <= 2 and conf < 0.70)
            return {"language": "en", "script": "Latin", "confidence": round(conf, 4), "ambiguous": is_short_ambig, "method": "indiclid_ftr"}

        # Require higher confidence for non-English Romanized predictions to avoid misclassifying English technical queries
        if conf >= 0.60 and margin >= 0.10 and len(words) >= 3:
            return {"language": top_iso, "script": "Latin", "confidence": round(conf, 4), "ambiguous": False, "method": "indiclid_ftr"}

        return {"language": "en", "script": "Latin", "confidence": round(1.0 - conf, 4), "ambiguous": len(words) <= 2, "method": "latin_default_en"}

    def detect_language(self, text: str) -> str:
        """Detect input language ISO code (backwards-compatible wrapper)."""
        return self.detect_language_detailed(text)["language"]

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
    # Citation, code & identifier protection
    # --------------------------------------------------

    def _protect_citations(self, text: str, protect_code: bool = True):
        placeholders = {}

        def _make_repl(match):
            key = f"ZXQKEEP{len(placeholders):04d}QXZ"
            placeholders[key] = match.group(0)
            return key

        protected_text = CITATION_RE.sub(_make_repl, text)
        if protect_code:
            # Protect fenced code blocks, inline code, URLs, and section references (§10.3)
            protected_text = re.sub(r"```.*?```", _make_repl, protected_text, flags=re.DOTALL)
            protected_text = re.sub(r"`[^`\n]+`", _make_repl, protected_text)
            protected_text = re.sub(r"https?://\S+", _make_repl, protected_text)
            protected_text = re.sub(r"§\s*\d+(?:\.\d+)*", _make_repl, protected_text)

        return protected_text, placeholders

    @staticmethod
    def _restore_citations(text: str, placeholders: dict) -> str:
        for key, original_val in placeholders.items():
            text = re.sub(
                re.escape(key),
                lambda _, val=original_val: val,
                text,
                flags=re.IGNORECASE,
            )

        return text

    def _make_cache_key(self, src_flores: str, tgt_flores: str, text: str) -> str:
        norm = re.sub(r"\s+", " ", text).strip()
        model_ver = f"{INDIC_EN_MODEL}|{EN_INDIC_MODEL}"
        raw = f"{src_flores}->{tgt_flores}|{model_ver}|{norm}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _cache_get(self, key: str) -> Optional[str]:
        entry = self._translation_cache.get(key)
        if entry is None:
            return None
        val, ts = entry
        if time.time() - ts > self.CACHE_TTL_SEC:
            self._translation_cache.pop(key, None)
            return None
        self._translation_cache.move_to_end(key)
        return val

    def _cache_put(self, key: str, val: str):
        if len(self._translation_cache) >= self.CACHE_MAX_SIZE:
            self._translation_cache.popitem(last=False)
        self._translation_cache[key] = (val, time.time())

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

    def translate_with_status(
        self,
        text: str,
        src_lang: str = "auto",
        tgt_lang: Optional[str] = None,
        protect_citations: bool = True,
        target_lang: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Translate text with explicit language-pair validation, LRU+TTL caching,
        code/citation protection, and observable failure status (no silent fakes).
        """
        if not text or not text.strip():
            return {
                "translated_text": text,
                "status": "skipped_empty",
                "src_lang": src_lang,
                "tgt_lang": tgt_lang or target_lang,
                "cached": False,
                "error": None,
            }

        if tgt_lang and target_lang and tgt_lang != target_lang:
            raise ValueError("Provide either tgt_lang or target_lang, or the same value for both.")

        destination = tgt_lang or target_lang
        if not destination:
            raise ValueError("A target language is required.")

        if not src_lang or src_lang == "auto":
            src_lang = self.detect_language(text)

        try:
            src_flores = self._resolve_language_code(src_lang)
            tgt_flores = self._resolve_language_code(destination)
        except ValueError as e:
            return {
                "translated_text": None,
                "status": "unsupported_pair",
                "src_lang": src_lang,
                "tgt_lang": destination,
                "cached": False,
                "error": str(e),
            }

        if src_flores == tgt_flores:
            return {
                "translated_text": text,
                "status": "skipped_same_lang",
                "src_lang": src_lang,
                "tgt_lang": destination,
                "cached": False,
                "error": None,
            }

        cache_key = self._make_cache_key(src_flores, tgt_flores, text)
        cached_val = self._cache_get(cache_key)
        if cached_val is not None:
            dest_iso = resolve_language_alias(destination) or destination
            cap = LANGUAGE_REGISTRY.get(dest_iso, {}).get("translation_support", "unknown")
            return {
                "translated_text": cached_val,
                "status": "ok",
                "src_lang": src_lang,
                "tgt_lang": destination,
                "capability": cap,
                "cached": True,
                "error": None,
            }

        logger.info("[TRANSLATE] %s -> %s | characters=%d", src_lang, destination, len(text))

        working_text = text
        placeholders = {}
        if protect_citations:
            working_text, placeholders = self._protect_citations(working_text, protect_code=True)

        try:
            chunks = self._split_text(working_text)
            translated_chunks = []
            for chunk in chunks:
                if src_flores != "eng_Latn" and tgt_flores != "eng_Latn":
                    intermediate = self._translate_batch([chunk], src_flores, "eng_Latn")
                    if not intermediate or not intermediate[0].strip():
                        raise RuntimeError("Empty intermediate pivot translation.")
                    translated = self._translate_batch([intermediate[0]], "eng_Latn", tgt_flores)
                else:
                    translated = self._translate_batch([chunk], src_flores, tgt_flores)

                if not translated or not translated[0].strip():
                    raise RuntimeError("Translation model returned empty output.")
                translated_chunks.append(translated[0])

            result = " ".join(part.strip() for part in translated_chunks if part.strip())
            if protect_citations and placeholders:
                result = self._restore_citations(result, placeholders)

            if not result.strip():
                return {
                    "translated_text": None,
                    "status": "empty_output",
                    "src_lang": src_lang,
                    "tgt_lang": destination,
                    "cached": False,
                    "error": "Translated result was empty.",
                }

            self._cache_put(cache_key, result)
            dest_iso = resolve_language_alias(destination) or destination
            cap = LANGUAGE_REGISTRY.get(dest_iso, {}).get("translation_support", "unknown")
            return {
                "translated_text": result,
                "status": "ok",
                "src_lang": src_lang,
                "tgt_lang": destination,
                "capability": cap,
                "cached": False,
                "error": None,
            }

        except Exception as error:
            logger.error("[TRANSLATE-FAIL] %s -> %s: %s", src_lang, destination, error)
            return {
                "translated_text": None,
                "status": "failed",
                "src_lang": src_lang,
                "tgt_lang": destination,
                "cached": False,
                "error": str(error),
            }

    def translate(
        self,
        text: str,
        src_lang: str = "auto",
        tgt_lang: Optional[str] = None,
        protect_citations: bool = False,
        target_lang: Optional[str] = None,
    ) -> str:
        """Backwards-compatible wrapper returning translated text (or original on failure)."""
        res = self.translate_with_status(
            text=text,
            src_lang=src_lang,
            tgt_lang=tgt_lang,
            protect_citations=protect_citations,
            target_lang=target_lang,
        )
        if res["status"] in ("ok", "skipped_same_lang", "skipped_empty") and res["translated_text"] is not None:
            return res["translated_text"]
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
