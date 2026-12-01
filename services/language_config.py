
from typing import Optional

"""
Central language configuration for IntelliDocs.

Contains:
- Application language codes
- IndicLID native and Romanized model labels
- Model compatibility
- Initial routing policy based on current validation results

IMPORTANT:
The accuracy categories are provisional. Current Romanized BERT
validation contains only three samples per language.
"""

LANGUAGE_CONFIG = {
    "as": {
        "name": "Assamese",
        "app_code": "asm_Beng",
        "native_script": ["Beng"],
        "native_labels": ["asm_Beng"],
        "roman_labels": ["asm_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 2,
        "roman_total": 3,
        "roman_policy": "hybrid",
    },
    "bn": {
        "name": "Bengali",
        "app_code": "ben_Beng",
        "native_script": ["Beng"],
        "native_labels": ["ben_Beng"],
        "roman_labels": ["ben_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 2,
        "roman_total": 3,
        "roman_policy": "hybrid",
    },
    "brx": {
        "name": "Bodo",
        "app_code": "brx_Deva",
        "native_script": ["Deva"],
        "native_labels": ["brx_Deva"],
        "roman_labels": ["brx_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "doi": {
        "name": "Dogri",
        "app_code": "doi_Deva",
        "native_script": ["Deva"],
        "native_labels": ["doi_Deva"],
        "roman_labels": [],
        "ftn": True,
        "ftr": False,
        "bert": False,
        "roman_correct": None,
        "roman_total": None,
        "roman_policy": "user_confirmation",
    },
    "gu": {
        "name": "Gujarati",
        "app_code": "guj_Gujr",
        "native_script": ["Gujr"],
        "native_labels": ["guj_Gujr"],
        "roman_labels": ["guj_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 1,
        "roman_total": 3,
        "roman_policy": "strong_fallback",
    },
    "hi": {
        "name": "Hindi",
        "app_code": "hin_Deva",
        "native_script": ["Deva"],
        "native_labels": ["hin_Deva"],
        "roman_labels": ["hin_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 1,
        "roman_total": 3,
        "roman_policy": "strong_fallback",
    },
    "kn": {
        "name": "Kannada",
        "app_code": "kan_Knda",
        "native_script": ["Knda"],
        "native_labels": ["kan_Knda"],
        "roman_labels": ["kan_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "ks": {
        "name": "Kashmiri",
        "app_code": "kas_Arab",
        "native_script": ["Arab", "Deva"],
        "native_labels": ["kas_Arab", "kas_Deva"],
        "roman_labels": ["kas_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 2,
        "roman_total": 3,
        "roman_policy": "hybrid",
    },
    "gom": {
        "name": "Konkani",
        "app_code": "gom_Deva",
        "native_script": ["Deva"],
        "native_labels": ["kok_Deva"],
        "roman_labels": ["kok_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "mai": {
        "name": "Maithili",
        "app_code": "mai_Deva",
        "native_script": ["Deva"],
        "native_labels": ["mai_Deva"],
        "roman_labels": ["mai_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 1,
        "roman_total": 3,
        "roman_policy": "strong_fallback",
    },
    "ml": {
        "name": "Malayalam",
        "app_code": "mal_Mlym",
        "native_script": ["Mlym"],
        "native_labels": ["mal_Mlym"],
        "roman_labels": ["mal_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 2,
        "roman_total": 3,
        "roman_policy": "hybrid",
    },
    "mni": {
        "name": "Manipuri",
        "app_code": "mni_Beng",
        "native_script": ["Beng", "Mtei"],
        "native_labels": ["mni_Beng", "mni_Meti"],
        "roman_labels": ["mni_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "mr": {
        "name": "Marathi",
        "app_code": "mar_Deva",
        "native_script": ["Deva"],
        "native_labels": ["mar_Deva"],
        "roman_labels": ["mar_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "npi": {
        "name": "Nepali",
        "app_code": "npi_Deva",
        "native_script": ["Deva"],
        "native_labels": ["nep_Deva"],
        "roman_labels": ["nep_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "or": {
        "name": "Odia",
        "app_code": "ory_Orya",
        "native_script": ["Orya"],
        "native_labels": ["ori_Orya"],
        "roman_labels": ["ori_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 2,
        "roman_total": 3,
        "roman_policy": "hybrid",
    },
    "pa": {
        "name": "Punjabi",
        "app_code": "pan_Guru",
        "native_script": ["Guru"],
        "native_labels": ["pan_Guru"],
        "roman_labels": ["pan_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 2,
        "roman_total": 3,
        "roman_policy": "hybrid",
    },
    "sa": {
        "name": "Sanskrit",
        "app_code": "san_Deva",
        "native_script": ["Deva"],
        "native_labels": ["san_Deva"],
        "roman_labels": ["san_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "sat": {
        "name": "Santali",
        "app_code": "sat_Olck",
        "native_script": ["Olck"],
        "native_labels": ["sat_Olck"],
        "roman_labels": [],
        "ftn": True,
        "ftr": False,
        "bert": False,
        "roman_correct": None,
        "roman_total": None,
        "roman_policy": "user_confirmation",
    },
    "sd": {
        "name": "Sindhi",
        "app_code": "snd_Arab",
        "native_script": ["Arab"],
        "native_labels": ["snd_Arab"],
        "roman_labels": ["snd_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "ta": {
        "name": "Tamil",
        "app_code": "tam_Taml",
        "native_script": ["Taml"],
        "native_labels": ["tam_Tamil"],
        "roman_labels": ["tam_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "te": {
        "name": "Telugu",
        "app_code": "tel_Telu",
        "native_script": ["Telu"],
        "native_labels": ["tel_Telu"],
        "roman_labels": ["tel_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 3,
        "roman_total": 3,
        "roman_policy": "candidate_primary",
    },
    "ur": {
        "name": "Urdu",
        "app_code": "urd_Arab",
        "native_script": ["Arab"],
        "native_labels": ["urd_Arab"],
        "roman_labels": ["urd_Latn"],
        "ftn": True,
        "ftr": True,
        "bert": True,
        "roman_correct": 0,
        "roman_total": 3,
        "roman_policy": "strong_fallback",
    },
}


# Model label to application language code.
# These aliases handle differences between IndicLID and IndicTrans2 labels.

MODEL_LABEL_TO_APP_CODE = {
    "asm_Beng": "asm_Beng",
    "ben_Beng": "ben_Beng",
    "brx_Deva": "brx_Deva",
    "doi_Deva": "doi_Deva",
    "guj_Gujr": "guj_Gujr",
    "hin_Deva": "hin_Deva",
    "kan_Knda": "kan_Knda",
    "kas_Arab": "kas_Arab",
    "kas_Deva": "kas_Deva",
    "kok_Deva": "gom_Deva",
    "mai_Deva": "mai_Deva",
    "mal_Mlym": "mal_Mlym",
    "mni_Beng": "mni_Beng",
    "mni_Meti": "mni_Beng",
    "mar_Deva": "mar_Deva",
    "nep_Deva": "npi_Deva",
    "ori_Orya": "ory_Orya",
    "pan_Guru": "pan_Guru",
    "san_Deva": "san_Deva",
    "sat_Olck": "sat_Olck",
    "snd_Arab": "snd_Arab",
    "tam_Tamil": "tam_Taml",
    "tel_Telu": "tel_Telu",
    "urd_Arab": "urd_Arab",

    "asm_Latn": "asm_Latn",
    "ben_Latn": "ben_Latn",
    "brx_Latn": "brx_Latn",
    "guj_Latn": "guj_Latn",
    "hin_Latn": "hin_Latn",
    "kan_Latn": "kan_Latn",
    "kas_Latn": "kas_Latn",
    "kok_Latn": "gom_Latn",
    "mai_Latn": "mai_Latn",
    "mal_Latn": "mal_Latn",
    "mni_Latn": "mni_Latn",
    "mar_Latn": "mar_Latn",
    "nep_Latn": "npi_Latn",
    "ori_Latn": "ory_Latn",
    "pan_Latn": "pan_Latn",
    "san_Latn": "san_Latn",
    "snd_Latn": "snd_Latn",
    "tam_Latn": "tam_Latn",
    "tel_Latn": "tel_Latn",
    "urd_Latn": "urd_Latn",
}


def get_language_config(language_code: str):
    """Return configuration for an application language code."""
    return LANGUAGE_CONFIG.get(language_code)


def get_language_by_model_label(model_label: str):
    """Find the language configuration corresponding to a model label."""
    app_code = MODEL_LABEL_TO_APP_CODE.get(model_label)

    if not app_code:
        return None

    for iso_code, config in LANGUAGE_CONFIG.items():
        if config["app_code"] == app_code:
            return iso_code, config

    return None


def get_romanized_policy(language_code: str) -> str:
    """Return the provisional Romanized detection policy."""
    config = get_language_config(language_code)

    if not config:
        return "user_confirmation"

    return config["roman_policy"]


def get_supported_languages():
    """Return all 22 configured scheduled languages."""
    return list(LANGUAGE_CONFIG.keys())


def get_model_compatibility(language_code: str):
    """Return model availability for a language."""
    config = get_language_config(language_code)

    if not config:
        return None

    return {
        "ftn": config["ftn"],
        "ftr": config["ftr"],
        "bert": config["bert"],
    }


# ---------------------------------------------------------------------------
# Centralized Language Registry (Phase 2 & Phase 4)
# ---------------------------------------------------------------------------

SCRIPT_RANGES = {
    "Deva": (0x0900, 0x097F),
    "Beng": (0x0980, 0x09FF),
    "Guru": (0x0A00, 0x0A7F),
    "Gujr": (0x0A80, 0x0AFF),
    "Orya": (0x0B00, 0x0B7F),
    "Taml": (0x0B80, 0x0BFF),
    "Telu": (0x0C00, 0x0C7F),
    "Knda": (0x0C80, 0x0CFF),
    "Mlym": (0x0D00, 0x0D7F),
    "Arab": (0x0600, 0x06FF),
    "Olck": (0x1C50, 0x1C7F),
    "Mtei": (0xABC0, 0xABFF),
}

UNIQUE_SCRIPT_TO_ISO = {
    "Guru": "pa",
    "Gujr": "gu",
    "Orya": "or",
    "Taml": "ta",
    "Telu": "te",
    "Knda": "kn",
    "Mlym": "ml",
    "Olck": "sat",
    "Mtei": "mni",
}

NATIVE_NAMES = {
    "en": "English",
    "as": "অসমীয়া",
    "bn": "বাংলা",
    "brx": "बड़ो",
    "doi": "डोगरी",
    "gom": "कोंकणी",
    "gu": "ગુજરાતી",
    "hi": "हिन्दी",
    "kn": "ಕನ್ನಡ",
    "ks": "کٲشُر",
    "mai": "मैथिली",
    "ml": "മലയാളം",
    "mni": "ꯃꯤꯇꯩ ꯂꯣꯟ",
    "mr": "मराठी",
    "ne": "नेपाली",
    "or": "ଓଡ଼ିଆ",
    "pa": "ਪੰਜਾਬੀ",
    "sa": "संस्कृतम्",
    "sat": "ᱥᱟᱱᱛᱟᱲᱤ",
    "sd": "سنڌي",
    "ta": "தமிழ்",
    "te": "తెలుగు",
    "ur": "اردو",
}

LANGUAGE_ALIASES = {
    "english": "en", "eng": "en", "eng_latn": "en",
    "assamese": "as", "asm": "as", "asm_beng": "as",
    "bengali": "bn", "bangla": "bn", "ben": "bn", "ben_beng": "bn",
    "bodo": "brx", "brx_deva": "brx",
    "dogri": "doi", "doi_deva": "doi",
    "konkani": "gom", "kok": "gom", "kok_deva": "gom", "gom_deva": "gom",
    "gujarati": "gu", "guj": "gu", "guj_gujr": "gu",
    "hindi": "hi", "hin": "hi", "hin_deva": "hi",
    "kannada": "kn", "kan": "kn", "kan_knda": "kn",
    "kashmiri": "ks", "kas": "ks", "kas_arab": "ks", "kas_deva": "ks",
    "maithili": "mai", "mai_deva": "mai",
    "malayalam": "ml", "mal": "ml", "mal_mlym": "ml",
    "manipuri": "mni", "meitei": "mni", "mni_beng": "mni", "mni_mtei": "mni", "mni_meti": "mni",
    "marathi": "mr", "mar": "mr", "mar_deva": "mr",
    "nepali": "ne", "nep": "ne", "npi": "ne", "nep_deva": "ne", "npi_deva": "ne",
    "odia": "or", "oriya": "or", "ori": "or", "ori_orya": "or", "ory_orya": "or",
    "punjabi": "pa", "pan": "pa", "pan_guru": "pa",
    "sanskrit": "sa", "san": "sa", "san_deva": "sa",
    "santali": "sat", "sat_olck": "sat",
    "sindhi": "sd", "snd": "sd", "snd_arab": "sd",
    "tamil": "ta", "tam": "ta", "tam_tamil": "ta", "tam_taml": "ta",
    "telugu": "te", "tel": "te", "tel_telu": "te",
    "urdu": "ur", "urd": "ur", "urd_arab": "ur",
}

# Expected primary script in LLM/translation output
EXPECTED_OUTPUT_SCRIPTS = {
    "en": ["Latn"],
    "as": ["Beng"],
    "bn": ["Beng"],
    "brx": ["Deva"],
    "doi": ["Deva"],
    "gom": ["Deva"],
    "gu": ["Gujr"],
    "hi": ["Deva"],
    "kn": ["Knda"],
    "ks": ["Arab", "Deva"],
    "mai": ["Deva"],
    "ml": ["Mlym"],
    "mni": ["Mtei", "Beng"],
    "mr": ["Deva"],
    "ne": ["Deva"],
    "or": ["Orya"],
    "pa": ["Guru"],
    "sa": ["Deva"],
    "sat": ["Olck"],
    "sd": ["Arab"],
    "ta": ["Taml"],
    "te": ["Telu"],
    "ur": ["Arab"],
}


def resolve_language_alias(code_or_name: Optional[str]) -> Optional[str]:
    """Normalize an ISO code, FLORES code, or language name to canonical app ISO code."""
    if not code_or_name:
        return None
    key = code_or_name.strip().lower()
    if key in LANGUAGE_CONFIG or key == "en":
        return key
    return LANGUAGE_ALIASES.get(key)


def get_language_registry() -> dict:
    """Return full centralized language registry for English + 22 Scheduled Indian languages."""
    reg = {
        "en": {
            "code": "en",
            "name": "English",
            "native_name": "English",
            "app_code": "eng_Latn",
            "supported_scripts": ["Latn"],
            "alt_scripts": [],
            "aliases": ["english", "eng", "eng_Latn"],
            "translation_support": "full",
            "detector_support": {"native_lid": True, "roman_lid": True, "script_unique": False},
            "validation_rules": {"expected_scripts": ["Latn"], "min_script_ratio": 0.50},
        }
    }
    for iso, cfg in LANGUAGE_CONFIG.items():
        scripts = EXPECTED_OUTPUT_SCRIPTS.get(iso, cfg.get("native_script", []))
        reg[iso] = {
            "code": iso,
            "name": cfg["name"],
            "native_name": NATIVE_NAMES.get(iso, cfg["name"]),
            "app_code": cfg["app_code"],
            "supported_scripts": scripts,
            "alt_scripts": [s for s in scripts[1:]] if len(scripts) > 1 else [],
            "aliases": [k for k, v in LANGUAGE_ALIASES.items() if v == iso],
            "translation_support": "full" if iso not in ("sat", "mni", "ks") else "limited",
            "detector_support": {
                "native_lid": cfg["ftn"],
                "roman_lid": cfg["ftr"],
                "script_unique": any(s in UNIQUE_SCRIPT_TO_ISO for s in scripts),
            },
            "validation_rules": {
                "expected_scripts": scripts,
                "min_script_ratio": 0.30,
            },
        }
    return reg


LANGUAGE_REGISTRY = get_language_registry()


def inspect_scripts(text: str) -> dict:
    """Count alphabetic characters per script block in text (ignoring code/citations)."""
    import re
    cleaned = re.sub(r"```.*?```", " ", text or "", flags=re.DOTALL)
    cleaned = re.sub(r"`[^`]+`", " ", cleaned)
    cleaned = re.sub(r"\[\s*Page\s*\d+\s*\]", " ", cleaned, flags=re.IGNORECASE)

    counts = {s: 0 for s in SCRIPT_RANGES}
    counts["Latn"] = 0
    total = 0

    for ch in cleaned:
        if not ch.isalpha():
            continue
        code = ord(ch)
        matched = False
        for sname, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= code <= hi:
                counts[sname] += 1
                matched = True
                break
        if not matched and ((65 <= code <= 90) or (97 <= code <= 122) or (0x00C0 <= code <= 0x024F)):
            counts["Latn"] += 1
        total += 1

    dominant = max(counts, key=lambda k: counts[k]) if total > 0 else "Latn"
    return {"counts": counts, "total_alpha": total, "dominant_script": dominant}

