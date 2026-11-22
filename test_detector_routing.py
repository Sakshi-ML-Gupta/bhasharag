from services.indiclid_detector import IndicLIDDetector

detector = IndicLIDDetector()

samples = [
    # Hindi
    "main hindi bhasha seekh raha hoon",
    "aap kaise hain",
    "mujhe paani chahiye",
    "mera naam rahul hai",
    "aaj mausam bahut accha hai",

    # Maithili
    "aham maithili bhasha bajait chhi",
    "tohar naam ki achhi",
    "ham ghar jaa rahal chhi",

    # Urdu
    "mujhe urdu zaban samajh aati hai",
    "aap kaise hain janab",
    "mera naam ali hai",

    # Gujarati
    "mane gujarati bhasha avde chhe",
    "tame kem cho",

    # Marathi
    "mala marathi bhasha shikaychi aahe",
    "tumhi kase aahat",
]


for text in samples:
    print("\n" + "=" * 65)
    print("INPUT:", text)

    try:
        result = detector.detect(text)

        print("\nFINAL DETECTION")
        print("Language:", result["language"])
        print("Candidate:", result["candidate_language"])
        print("Confidence:", round(result["confidence"], 4))
        print("Status:", result["status"])
        print("Reason:", result["reason"])

        print("\nBERT TOP CANDIDATES")
        bert_candidates = detector._predict_bert_all(text)

        for item in bert_candidates[:5]:
            print(
                item.get("language"),
                item.get("label"),
                round(item.get("confidence", 0), 4)
            )

        print("\nFASTTEXT TOP CANDIDATES")
        ftr_candidates = detector._predict_fasttext(
            detector.roman_model,
            text,
            "IndicLID-FTR",
            k=5,
        )

        for item in ftr_candidates[:5]:
            print(
                item.get("language"),
                item.get("label"),
                round(item.get("confidence", 0), 4)
            )

    except Exception as exc:
        print("ERROR:", repr(exc))

detector.unload_bert()
