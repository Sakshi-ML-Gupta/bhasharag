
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
