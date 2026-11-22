
import gc
import logging
import re
import unicodedata
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

import torch
import fasttext
from transformers import AutoTokenizer

from services.language_config import (
    LANGUAGE_CONFIG,
    MODEL_LABEL_TO_APP_CODE,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_ROOT = PROJECT_ROOT / "IndicLID" / "models"

BERT_MODEL_NAME = "ai4bharat/IndicBERTv2-MLM-only"

# Provisional thresholds. These must be calibrated using a larger
# validation dataset before production use.
NATIVE_MIN_CONFIDENCE = 0.60
NATIVE_MIN_MARGIN = 0.15

ROMAN_MIN_CONFIDENCE = 0.70
ROMAN_MIN_MARGIN = 0.15
# Provisional thresholds for BERT-primary Romanized detection
BERT_PRIMARY_MIN_CONFIDENCE = 0.90
BERT_PRIMARY_MIN_MARGIN = 0.20

# BERT checkpoint has exactly 22 output classes.
# Do not add native labels to this mapping.
BERT_LABELS = {
    0: "asm_Latn",
    1: "ben_Latn",
    2: "brx_Latn",
    3: "guj_Latn",
    4: "hin_Latn",
    5: "kan_Latn",
    6: "kas_Latn",
    7: "kok_Latn",
    8: "mai_Latn",
    9: "mal_Latn",
    10: "mni_Latn",
    11: "mar_Latn",
    12: "nep_Latn",
    13: "ori_Latn",
    14: "pan_Latn",
    15: "san_Latn",
    16: "snd_Latn",
    17: "tam_Latn",
    18: "tel_Latn",
    19: "urd_Latn",
    20: "eng_Latn",
    21: "other",
}

# IndicLID model labels -> application ISO codes.
LABEL_TO_ISO = {
    "asm_Beng": "as",
    "asm_Latn": "as",
    "ben_Beng": "bn",
    "ben_Latn": "bn",
    "brx_Deva": "brx",
    "brx_Latn": "brx",
    "doi_Deva": "doi",
    "guj_Gujr": "gu",
    "guj_Latn": "gu",
    "hin_Deva": "hi",
    "hin_Latn": "hi",
    "kan_Knda": "kn",
    "kan_Latn": "kn",
    "kas_Arab": "ks",
    "kas_Deva": "ks",
    "kas_Latn": "ks",
    "kok_Deva": "gom",
    "kok_Latn": "gom",
    "mai_Deva": "mai",
    "mai_Latn": "mai",
    "mal_Mlym": "ml",
    "mal_Latn": "ml",
    "mni_Beng": "mni",
    "mni_Meti": "mni",
    "mni_Latn": "mni",
    "mar_Deva": "mr",
    "mar_Latn": "mr",
    "nep_Deva": "ne",
    "nep_Latn": "ne",
    "ori_Orya": "or",
    "ori_Latn": "or",
    "pan_Guru": "pa",
    "pan_Latn": "pa",
    "san_Deva": "sa",
    "san_Latn": "sa",
    "sat_Olck": "sat",
    "snd_Arab": "sd",
    "snd_Latn": "sd",
    "tam_Tamil": "ta",
    "tam_Latn": "ta",
    "tel_Telu": "te",
    "tel_Latn": "te",
    "urd_Arab": "ur",
    "urd_Latn": "ur",
    "eng_Latn": "en",
}

SUPPORTED_TRANSLATION_ISO = {
    "as", "bn", "brx", "doi", "en", "gom", "gu",
    "hi", "kn", "ks", "mai", "ml", "mr", "mni",
    "ne", "or", "pa", "sa", "sat", "sd", "ta",
    "te", "ur",
}

# Application ISO code -> language_config.py key.
# A few application ISO codes differ from the configuration keys.
ISO_TO_CONFIG_KEY = {
    "ne": "npi",
}

# Unicode ranges for script identification.
# These identify writing systems, not languages.
SCRIPT_RANGES = {
    "Latn": [(0x0041, 0x024F), (0x1E00, 0x1EFF)],
    "Deva": [(0x0900, 0x097F)],
    "Beng": [(0x0980, 0x09FF)],
    "Gujr": [(0x0A80, 0x0AFF)],
    "Guru": [(0x0A00, 0x0A7F)],
    "Orya": [(0x0B00, 0x0B7F)],
    "Taml": [(0x0B80, 0x0BFF)],
    "Telu": [(0x0C00, 0x0C7F)],
    "Knda": [(0x0C80, 0x0CFF)],
    "Mlym": [(0x0D00, 0x0D7F)],
    "Arab": [(0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF)],
    "Mtei": [(0xABC0, 0xABFF)],
    "Olck": [(0x1C50, 0x1C7F)],
}

# Multiple languages use these scripts.
# A native-script prediction in these groups requires confirmation.
SHARED_NATIVE_SCRIPTS = {
    "Deva",
    "Beng",
    "Arab",
}


class IndicLIDDetector:

    def __init__(self):
        self.device = torch.device("cpu")

        self.native_model = None
        self.roman_model = None

        self.bert_model = None
        self.bert_tokenizer = None

        self.native_path = (
            MODEL_ROOT / "native" / "indiclid-ftn"
            / "model_baseline_roman.bin"
        )

        self.roman_path = (
            MODEL_ROOT / "roman" / "indiclid-ftr"
            / "model_baseline_roman.bin"
        )

        self.bert_path = (
            MODEL_ROOT / "indiclid-bert"
            / "basline_nn_simple.pt"
        )

        self._load_fasttext_models()

    # ---------------------------------------------------------
    # Model loading
    # ---------------------------------------------------------

    def _load_fasttext_models(self):
        if not self.native_path.is_file():
            raise FileNotFoundError(
                f"Native IndicLID model missing: {self.native_path}"
            )

        if not self.roman_path.is_file():
            raise FileNotFoundError(
                f"Roman IndicLID model missing: {self.roman_path}"
            )

        self.native_model = fasttext.load_model(
            str(self.native_path)
        )

        self.roman_model = fasttext.load_model(
            str(self.roman_path)
        )

        logger.info("IndicLID FTN and FTR loaded.")

    def _load_bert(self):
        if self.bert_model is not None:
            return

        if not self.bert_path.is_file():
            raise FileNotFoundError(
                f"IndicLID-BERT checkpoint missing: {self.bert_path}"
            )

        logger.info("Loading IndicLID-BERT on CPU.")

        self.bert_tokenizer = AutoTokenizer.from_pretrained(
            BERT_MODEL_NAME
        )

        self.bert_model = torch.load(
            self.bert_path,
            map_location=self.device,
            weights_only=False,
        )

        self.bert_model.to(self.device)
        self.bert_model.eval()

        # Compatibility patch for the installed Transformers version.
        # This was verified successfully in the isolated BERT test.
        if hasattr(self.bert_model, "bert"):
            self.bert_model.bert.attn_implementation = "eager"
            self.bert_model.bert.config._attn_implementation = "eager"

        logger.info("IndicLID-BERT loaded successfully.")

    # ---------------------------------------------------------
    # Text and script utilities
    # ---------------------------------------------------------

    @staticmethod
    def _clean_text(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _latin_percentage(text: str) -> float:
        relevant = [ch for ch in text if ch.isalnum()]

        if not relevant:
            return 0.0

        latin = sum(
            1 for ch in relevant
            if "LATIN" in unicodedata.name(ch, "")
        )

        return latin / len(relevant)

    @staticmethod
    def _get_script_counts(text: str) -> Dict[str, int]:
        counts = {}

        for ch in text:
            if not ch.isalnum():
                continue

            codepoint = ord(ch)

            for script, ranges in SCRIPT_RANGES.items():
                if any(start <= codepoint <= end for start, end in ranges):
                    counts[script] = counts.get(script, 0) + 1
                    break

        return counts

    @classmethod
    def _detect_script(cls, text: str) -> Tuple[str, float]:
        counts = cls._get_script_counts(text)

        if not counts:
            return "unknown", 0.0

        total = sum(counts.values())
        script, count = max(
            counts.items(),
            key=lambda item: item[1],
        )

        return script, count / total

    @staticmethod
    def _config_key(iso_code: Optional[str]) -> Optional[str]:
        if not iso_code:
            return None

        return ISO_TO_CONFIG_KEY.get(iso_code, iso_code)

    @staticmethod
    def _model_label_to_iso(label: str) -> Optional[str]:
        return LABEL_TO_ISO.get(label)

    @staticmethod
    def _get_margin(candidates: List[Dict[str, Any]]) -> float:
        if not candidates:
            return 0.0

        if len(candidates) == 1:
            return candidates[0]["confidence"]

        return (
            candidates[0]["confidence"]
            - candidates[1]["confidence"]
        )

    @staticmethod
    def _top_candidate(
        candidates: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        return candidates[0] if candidates else None

    # ---------------------------------------------------------
    # FastText predictions
    # ---------------------------------------------------------

    def _predict_fasttext(
        self,
        model,
        text: str,
        model_name: str,
        k: int = 5,
    ) -> List[Dict[str, Any]]:

        labels, scores = model.predict(text, k=k)

        results = []

        for label, score in zip(labels, scores):
            clean_label = label.replace("__label__", "")

            results.append({
                "label": clean_label,
                "language": self._model_label_to_iso(clean_label),
                "confidence": float(score),
                "model": model_name,
            })

        return results

    # ---------------------------------------------------------
    # BERT predictions
    # ---------------------------------------------------------

    @torch.inference_mode()
    def _predict_bert_all(
        self,
        text: str,
    ) -> List[Dict[str, Any]]:

        self._load_bert()

        encoded = self.bert_tokenizer(
            [text],
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        )

        encoded = {
            key: value.to(self.device)
            for key, value in encoded.items()
        }

        output = self.bert_model(**encoded)

        probabilities = torch.softmax(
            output.logits,
            dim=-1,
        )[0]

        if len(probabilities) != len(BERT_LABELS):
            raise ValueError(
                "Unexpected BERT output size: "
                f"{len(probabilities)}. Expected {len(BERT_LABELS)}."
            )

        sorted_ids = torch.argsort(
            probabilities,
            descending=True,
        ).tolist()

        results = []

        for class_id in sorted_ids[:5]:
            label = BERT_LABELS.get(class_id, "other")

            results.append({
                "label": label,
                "language": self._model_label_to_iso(label),
                "confidence": float(probabilities[class_id].item()),
                "model": "IndicLID-BERT",
            })

        return results

    # ---------------------------------------------------------
    # Compatibility and result helpers
    # ---------------------------------------------------------

    @staticmethod
    def _is_model_compatible(label: str) -> bool:
        return label in MODEL_LABEL_TO_APP_CODE

    @staticmethod
    def _native_script_compatible(
        iso_code: Optional[str],
        detected_script: str,
    ) -> bool:

        if not iso_code or detected_script == "unknown":
            return False

        config_key = ISO_TO_CONFIG_KEY.get(iso_code, iso_code)
        config = LANGUAGE_CONFIG.get(config_key)

        if not config:
            return False

        return detected_script in config["native_script"]

    def _make_result(
        self,
        candidate: Optional[Dict[str, Any]],
        script: str,
        detected_script: str,
        status: str,
        reason: str,
        top_candidates: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:

        iso_code = candidate.get("language") if candidate else None
        label = candidate.get("label") if candidate else None
        confidence = (
            candidate.get("confidence", 0.0)
            if candidate else 0.0
        )

        is_roman = script == "roman"

        result = {
            # Set only when the detector considers the result acceptable.
            # For uncertain predictions, use candidate_language instead.
            "language": iso_code if status == "detected" else None,

            "candidate_language": iso_code,
            "label": label,
            "script": script,
            "detected_script": detected_script,
            "confidence": confidence,
            "model": candidate.get("model") if candidate else "none",
            "status": status,
            "reason": reason,
            "needs_confirmation": status != "detected",
            "transliteration_required": (
                is_roman and iso_code is not None and iso_code != "en"
            ),
            "translation_supported": (
                iso_code in SUPPORTED_TRANSLATION_ISO
                if iso_code else False
            ),
            "top_candidates": top_candidates or [],
        }

        return result

    # ---------------------------------------------------------
    # Native-script detection
    # ---------------------------------------------------------

    def _detect_native(
        self,
        text: str,
        detected_script: str,
    ) -> Dict[str, Any]:

        candidates = self._predict_fasttext(
            self.native_model,
            text,
            "IndicLID-FTN",
            k=5,
        )

        # Remove predictions incompatible with the actual script.
        compatible = [
            item for item in candidates
            if item["language"]
            and self._native_script_compatible(
                item["language"],
                detected_script,
            )
        ]

        if not compatible:
            return self._make_result(
                candidate=None,
                script="native",
                detected_script=detected_script,
                status="uncertain",
                reason="No compatible native-script prediction.",
                top_candidates=candidates,
            )

        best = compatible[0]
        margin = self._get_margin(compatible)

        # A shared script cannot uniquely identify a language.
        # Require user confirmation even when FTN is confident.
        if detected_script in SHARED_NATIVE_SCRIPTS:
            return self._make_result(
                candidate=best,
                script="native",
                detected_script=detected_script,
                status="needs_confirmation",
                reason=(
                    "Multiple supported languages use this script. "
                    "FTN prediction is a candidate, not a confirmed language."
                ),
                top_candidates=compatible,
            )

        if (
            best["confidence"] < NATIVE_MIN_CONFIDENCE
            or margin < NATIVE_MIN_MARGIN
        ):
            return self._make_result(
                candidate=best,
                script="native",
                detected_script=detected_script,
                status="needs_confirmation",
                reason="Native prediction did not pass confidence checks.",
                top_candidates=compatible,
            )

        return self._make_result(
            candidate=best,
            script="native",
            detected_script=detected_script,
            status="detected",
            reason="Native model prediction passed script and confidence checks.",
            top_candidates=compatible,
        )

    # ---------------------------------------------------------
    # Romanized detection
    # ---------------------------------------------------------

    
    def _detect_roman(self, text: str) -> Dict[str, Any]:
        """
        Detect Romanized Indian-language text.

        Automatically selects the best supported candidate.
        Native-script detection is not affected by this function.
        """

        ftr_candidates = self._predict_fasttext(
            self.roman_model, text, "IndicLID-FTR", k=5,
        )

        bert_candidates = self._predict_bert_all(text)

        ftr_best = self._top_candidate(ftr_candidates)
        bert_best = self._top_candidate(bert_candidates)

    # ---------------------------------------------------------
    # Helper: check whether a Romanized candidate is supported
    # ---------------------------------------------------------

        def is_supported(candidate):
            if not candidate:
                return False

            iso_code = candidate.get("language")

            if not iso_code:
                return False

            if iso_code not in SUPPORTED_TRANSLATION_ISO:
                return False

            config_key = self._config_key(iso_code)
            language_config = LANGUAGE_CONFIG.get(config_key)

            if not language_config:
                return False

            if not language_config.get("roman_labels"):
                return False

            return True

    # ---------------------------------------------------------
    # Case 1: BERT cannot identify the language
    # Try FastText as a fallback.
    # ---------------------------------------------------------

        if not bert_best or bert_best.get("label") == "other":

            if is_supported(ftr_best):
                return self._make_result(
                    candidate=ftr_best,
                    script="roman",
                    detected_script="Latn",
                    status="detected",
                    reason=(
                        "BERT could not identify the language. "
                        "FastText's best supported candidate was "
                        "automatically selected. Reliability may be low."
                    ),
                    top_candidates=bert_candidates,
                )

            return self._make_result(
                candidate=ftr_best,
                script="roman",
                detected_script="Latn",
                status="uncertain",
                reason=(
                    "Neither model produced a supported Romanized "
                    "language candidate."
                ),
                top_candidates=bert_candidates,
            )

    # ---------------------------------------------------------
    # Case 2: English
    # ---------------------------------------------------------

        if bert_best.get("language") == "en":
            return self._make_result(
                candidate=bert_best,
                script="roman",
                detected_script="Latn",
                status="detected",
                reason=(
                    "English was automatically selected as the "
                    "best BERT prediction."
                ),
                top_candidates=bert_candidates,
            )

    # ---------------------------------------------------------
    # Case 3: Validate the BERT candidate
    # ---------------------------------------------------------

        iso_code = bert_best.get("language")
        config_key = self._config_key(iso_code)
        language_config = LANGUAGE_CONFIG.get(config_key)

        if not language_config:
            return self._make_result(
                candidate=bert_best,
                script="roman",
                detected_script="Latn",
                status="uncertain",
                reason=(
                    "No application language configuration exists "
                    "for the predicted language."
                ),
                top_candidates=bert_candidates,
            )

        if iso_code not in SUPPORTED_TRANSLATION_ISO:
            return self._make_result(
                candidate=bert_best,
                script="roman",
                detected_script="Latn",
                status="uncertain",
                reason=(
                    "The predicted language is not supported "
                    "by the translation configuration."
                ),
                top_candidates=bert_candidates,
            )

    # Dogri and Santali currently lack compatible Romanized labels.
        if not language_config.get("roman_labels"):
            return self._make_result(
                candidate=bert_best,
                script="roman",
                detected_script="Latn",
                status="needs_confirmation",
                reason=(
                    "The current models do not have a compatible "
                    "Romanized label for this language."
                ),
                top_candidates=bert_candidates,
            )

    # ---------------------------------------------------------
    # Case 4: Evaluate model agreement and confidence
    # ---------------------------------------------------------

        bert_margin = self._get_margin(bert_candidates)

        ftr_agrees = (
            ftr_best is not None
            and ftr_best.get("language") == iso_code
        )

        bert_confidence = bert_best.get("confidence", 0.0)

        policy = language_config.get("roman_policy", "")

    # Strongest available evidence: BERT and FastText agree.
        if (
            ftr_agrees
            and bert_confidence >= 0.75
            and bert_margin >= 0.20
        ):
            reason = (
                "BERT and FastText agree on the Romanized language. "
                "The candidate passed the provisional confidence "
                "and margin checks."
            )

    # BERT is sufficiently confident, even without FastText agreement.
        elif (
            bert_confidence >= BERT_PRIMARY_MIN_CONFIDENCE
            and bert_margin >= BERT_PRIMARY_MIN_MARGIN
        ):
            reason = (
                "BERT's best supported candidate was automatically "
                "selected. FastText did not provide supporting agreement. "
                "Reliability is lower."
            )

    # Automatically select the best candidate even when confidence
    # or margin is insufficient.
        else:
            reason = (
                "The best supported BERT candidate was automatically "
                "selected despite insufficient confidence or candidate "
                "margin. This prediction has low reliability."
            )

    # Make the selection automatic for every supported Romanized
    # language, including languages previously marked strong_fallback.
        if policy == "strong_fallback":
            reason = (
                "This language has shown weak validation performance. "
                "The best supported BERT candidate was automatically "
                "selected. Verify the result when accuracy is important."
            )

        return self._make_result(
            candidate=bert_best,
            script="roman",
            detected_script="Latn",
            status="detected",
            reason=reason,
            top_candidates=bert_candidates,
        )


    # ---------------------------------------------------------
    # Public detection API
    # ---------------------------------------------------------

    def detect(self, text: str) -> Dict[str, Any]:

        if not text or not text.strip():
            return {
                "language": None,
                "candidate_language": None,
                "label": None,
                "script": "unknown",
                "detected_script": "unknown",
                "confidence": 0.0,
                "model": "none",
                "status": "uncertain",
                "reason": "Empty input.",
                "needs_confirmation": True,
                "transliteration_required": False,
                "translation_supported": False,
                "top_candidates": [],
            }

        cleaned = self._clean_text(text)

        detected_script, script_ratio = self._detect_script(cleaned)

        if detected_script == "unknown":
            return self._make_result(
                candidate=None,
                script="unknown",
                detected_script="unknown",
                status="uncertain",
                reason="No recognizable script was found.",
            )

        latin_ratio = self._latin_percentage(cleaned)

        # A majority of Latin characters indicates Romanized input.
        # Otherwise, route through native-script detection.
        if latin_ratio > 0.50:
            result = self._detect_roman(cleaned)
        else:
            result = self._detect_native(
                cleaned,
                detected_script,
            )

        logger.info(
            "[IndicLID] status=%s candidate=%s script=%s "
            "confidence=%.4f model=%s reason=%s",
            result["status"],
            result["candidate_language"],
            result["detected_script"],
            result["confidence"],
            result["model"],
            result["reason"],
        )

        return result

    # ---------------------------------------------------------
    # Memory management
    # ---------------------------------------------------------

    def unload_bert(self):
        """Release BERT memory when it is not needed."""

        self.bert_model = None
        self.bert_tokenizer = None

        gc.collect()

        logger.info("IndicLID-BERT released from memory.")
