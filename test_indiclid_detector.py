
from pathlib import Path
import torch
from transformers import AutoTokenizer
from collections import defaultdict
import gc

ROOT = Path(__file__).resolve().parent

CHECKPOINT = (
    ROOT / "IndicLID" / "models" /
    "indiclid-bert" / "basline_nn_simple.pt"
)

MODEL_NAME = "ai4bharat/IndicBERTv2-MLM-only"

LABELS = [
    "asm_Latn", "ben_Latn", "brx_Latn", "guj_Latn",
    "hin_Latn", "kan_Latn", "kas_Latn", "kok_Latn",
    "mai_Latn", "mal_Latn", "mni_Latn", "mar_Latn",
    "nep_Latn", "ori_Latn", "pan_Latn", "san_Latn",
    "snd_Latn", "tam_Latn", "tel_Latn", "urd_Latn",
    "eng_Latn", "other",
]

# Multiple independent examples per language.
TESTS = {
    "hin_Latn": [
        "main hindi bhasha seekh raha hoon",
        "mujhe bharat ke bare mein jankari chahiye",
        "aaj mausam bahut achha hai",
    ],
    "mar_Latn": [
        "mala marathi bhasha shikaychi aahe",
        "tumhi kase aahat",
        "aaj hava khup chhan aahe",
    ],
    "ben_Latn": [
        "ami bangla bhasha shikhchi",
        "tumi kemon acho",
        "amar desh bangladesh",
    ],
    "guj_Latn": [
        "hu gujarati bhasha shikhu chhu",
        "tame kem cho",
        "mane pani joie chhe",
    ],
    "nep_Latn": [
        "ma nepali bhasa sikdai chhu",
        "tapai lai kasto chha",
        "malai pani chahinchha",
    ],
    "urd_Latn": [
        "main urdu zaban seekh raha hoon",
        "aap kaise hain",
        "mujhe pani chahiye",
    ],
    "tam_Latn": [
        "naan tamil mozhi katrukkolgiren",
        "neenga eppadi irukkeenga",
        "enakku thanni venum",
    ],
    "tel_Latn": [
        "nenu telugu nerchukuntunnanu",
        "meeru ela unnaru",
        "naaku neeru kavali",
    ],
    "kan_Latn": [
        "nanu kannada kalita iddene",
        "neevu hegiddira",
        "nanage neeru beku",
    ],
    "mal_Latn": [
        "njan malayalam bhasha padikkunnu",
        "ningal sukhamano",
        "enikku vellam venam",
    ],
    "asm_Latn": [
        "moi axomiya bhaxa xikhi asu",
        "tumi kene asa",
        "mur naam rahul",
    ],
    "kok_Latn": [
        "hanv konkani bhas shikta",
        "tum koso asa",
        "maka udok zai",
    ],
    "mai_Latn": [
        "ham maithili bhasha sikh rahal chhi",
        "ahank kehan chhi",
        "hamra pani chahi",
    ],
    "mni_Latn": [
        "ei meiteilon tamliba",
        "adubu karamna nungshi",
        "eina chak chaoba",
    ],
    "pan_Latn": [
        "main punjabi bhasha sikh reha haan",
        "tusi kiven ho",
        "mainu pani chahida hai",
    ],
    "ori_Latn": [
        "mu odia bhasa sikhuchi",
        "tume kemiti acha",
        "mote pani darkar",
    ],
    "san_Latn": [
        "aham sanskritam pathami",
        "bhavan katham asti",
        "aham jalam icchami",
    ],
    "snd_Latn": [
        "maan sindhi boli sikhi rahyo aahiyan",
        "tawhan keda aahyo",
        "maan pani chahiyan tho",
    ],
    "kas_Latn": [
        "be chus koshur zaban seekhan",
        "tohi chivaar chukh",
        "me chhu pani"
    ],
    "brx_Latn": [
        "ang bodo rao solongasin",
        "nwng ma khangdw",
        "angni mung rahul"
    ],
    "eng_Latn": [
        "Hello, how are you?",
        "I am learning artificial intelligence.",
        "Please explain how a database works.",
    ],
}

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

print("Loading checkpoint...")
model = torch.load(
    CHECKPOINT,
    map_location="cpu",
    weights_only=False,
)

model.eval()

if hasattr(model, "bert"):
    model.bert.attn_implementation = "eager"
    model.bert.config._attn_implementation = "eager"

correct = 0
total = 0
results = defaultdict(lambda: [0, 0])

try:
    for expected, samples in TESTS.items():
        print("\n" + "=" * 80)
        print("EXPECTED:", expected)

        for sample in samples:
            encoded = tokenizer(
                [sample],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=512,
            )

            with torch.inference_mode():
                output = model(**encoded)

            probabilities = torch.softmax(
                output.logits, dim=-1
            )[0]

            predicted_id = int(probabilities.argmax().item())
            predicted = LABELS[predicted_id]
            confidence = float(probabilities[predicted_id])

            is_correct = predicted == expected

            total += 1
            results[expected][1] += 1

            if is_correct:
                correct += 1
                results[expected][0] += 1

            print(
                f"{'PASS' if is_correct else 'FAIL'} | "
                f"Predicted: {predicted:10} | "
                f"Confidence: {confidence:.4f} | "
                f"Input: {sample}"
            )

    print("\n" + "=" * 80)
    print("LANGUAGE-WISE RESULTS")

    for language, (right, count) in results.items():
        print(
            f"{language:12} {right}/{count} "
            f"({right / count * 100:.2f}%)"
        )

    print("\nOVERALL")
    print("Correct:", correct)
    print("Total:", total)
    print("Accuracy:", round(correct / total * 100, 2), "%")

finally:
    del model
    del tokenizer
    gc.collect()
