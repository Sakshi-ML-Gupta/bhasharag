
import csv
import gc
import logging
import sys
from collections import Counter
from pathlib import Path

import torch

# ---------------------------------------------------------
# Project paths and existing IndicLID model configuration
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from services.indiclid_detector import (
    IndicLIDDetector,
    MODEL_ROOT,
    BERT_MODEL_NAME,
    BERT_LABELS,
)

DATA_DIR = PROJECT_ROOT / "evaluation_results"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATASET_FILE = DATA_DIR / "romanized_test_dataset.csv"
PREDICTIONS_FILE = DATA_DIR / "romanized_predictions.csv"
REPORT_FILE = DATA_DIR / "romanized_classification_report.csv"
CONFUSION_FILE = DATA_DIR / "romanized_confusion_matrix.csv"

CHECKPOINT = MODEL_ROOT / "indiclid-bert" / "basline_nn_simple.pt"

logging.basicConfig(level=logging.WARNING)


# ---------------------------------------------------------
# Initial test dataset
# ---------------------------------------------------------

SEED_DATA = [
    ("hin_Latn", "main hindi bhasha seekh raha hoon"),
    ("hin_Latn", "mujhe bharat ke bare mein jankari chahiye"),
    ("hin_Latn", "aaj mausam bahut achha hai"),

    ("mar_Latn", "mala marathi bhasha shikaychi aahe"),
    ("mar_Latn", "tumhi kase aahat"),
    ("mar_Latn", "aaj hava khup chhan aahe"),

    ("ben_Latn", "ami bangla bhasha shikhchi"),
    ("ben_Latn", "tumi kemon acho"),
    ("ben_Latn", "amar desh bangladesh"),

    ("guj_Latn", "hu gujarati bhasha shikhu chhu"),
    ("guj_Latn", "tame kem cho"),
    ("guj_Latn", "mane pani joie chhe"),

    ("nep_Latn", "ma nepali bhasa sikdai chhu"),
    ("nep_Latn", "tapai lai kasto chha"),
    ("nep_Latn", "malai pani chahinchha"),

    ("urd_Latn", "main urdu zaban seekh raha hoon"),
    ("urd_Latn", "aap kaise hain"),
    ("urd_Latn", "mujhe pani chahiye"),

    ("tam_Latn", "naan tamil mozhi katrukkolgiren"),
    ("tam_Latn", "neenga eppadi irukkeenga"),
    ("tam_Latn", "enakku thanni venum"),

    ("tel_Latn", "nenu telugu nerchukuntunnanu"),
    ("tel_Latn", "meeru ela unnaru"),
    ("tel_Latn", "naaku neeru kavali"),

    ("kan_Latn", "nanu kannada kalita iddene"),
    ("kan_Latn", "neevu hegiddira"),
    ("kan_Latn", "nanage neeru beku"),

    ("mal_Latn", "njan malayalam bhasha padikkunnu"),
    ("mal_Latn", "ningal sukhamano"),
    ("mal_Latn", "enikku vellam venam"),

    ("asm_Latn", "moi axomiya bhaxa xikhi asu"),
    ("asm_Latn", "tumi kene asa"),
    ("asm_Latn", "mur naam rahul"),

    ("kok_Latn", "hanv konkani bhas shikta"),
    ("kok_Latn", "tum koso asa"),
    ("kok_Latn", "maka udok zai"),

    ("mai_Latn", "ham maithili bhasha sikh rahal chhi"),
    ("mai_Latn", "ahank kehan chhi"),
    ("mai_Latn", "hamra pani chahi"),

    ("mni_Latn", "ei meiteilon tamliba"),
    ("mni_Latn", "adubu karamna nungshi"),
    ("mni_Latn", "eina chak chaoba"),

    ("pan_Latn", "main punjabi bhasha sikh reha haan"),
    ("pan_Latn", "tusi kiven ho"),
    ("pan_Latn", "mainu pani chahida hai"),

    ("ori_Latn", "mu odia bhasa sikhuchi"),
    ("ori_Latn", "tume kemiti acha"),
    ("ori_Latn", "mote pani darkar"),

    ("san_Latn", "aham sanskritam pathami"),
    ("san_Latn", "bhavan katham asti"),
    ("san_Latn", "aham jalam icchami"),

    ("snd_Latn", "maan sindhi boli sikhi rahyo aahiyan"),
    ("snd_Latn", "tawhan keda aahyo"),
    ("snd_Latn", "maan pani chahiyan tho"),

    ("kas_Latn", "be chus koshur zaban seekhan"),
    ("kas_Latn", "tohi chivaar chukh"),
    ("kas_Latn", "me chhu pani"),

    ("brx_Latn", "ang bodo rao solongasin"),
    ("brx_Latn", "nwng ma khangdw"),
    ("brx_Latn", "angni mung rahul"),

    ("eng_Latn", "Hello, how are you?"),
    ("eng_Latn", "I am learning artificial intelligence."),
    ("eng_Latn", "Please explain how a database works."),
]


def create_dataset_if_missing():
    """Create the initial CSV only when it does not already exist."""

    if DATASET_FILE.exists():
        print(f"Using existing dataset: {DATASET_FILE}")
        return

    with DATASET_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["expected_label", "text"])
        writer.writerows(SEED_DATA)

    print(f"Created initial dataset: {DATASET_FILE}")
    print(f"Initial samples: {len(SEED_DATA)}")


# ---------------------------------------------------------
# Load only BERT, without loading FastText models
# ---------------------------------------------------------

def load_bert_only():
    if not CHECKPOINT.is_file():
        raise FileNotFoundError(
            f"IndicLID checkpoint not found: {CHECKPOINT}"
        )

    detector = IndicLIDDetector.__new__(IndicLIDDetector)

    detector.device = torch.device("cpu")
    detector.bert_path = CHECKPOINT
    detector.bert_model = None
    detector.bert_tokenizer = None

    detector._load_bert()

    return detector


# ---------------------------------------------------------
# Read and validate dataset
# ---------------------------------------------------------

def read_dataset():
    samples = []

    with DATASET_FILE.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        required = {"expected_label", "text"}

        if not reader.fieldnames or not required.issubset(
            set(reader.fieldnames)
        ):
            raise ValueError(
                "CSV must contain expected_label and text columns."
            )

        for row_number, row in enumerate(reader, start=2):
            expected = (row.get("expected_label") or "").strip()
            text = (row.get("text") or "").strip()

            if not expected or not text:
                print(
                    f"Skipping incomplete CSV row {row_number}"
                )
                continue

            samples.append({
                "expected": expected,
                "text": text,
            })

    if not samples:
        raise ValueError("Dataset contains no valid samples.")

    return samples


# ---------------------------------------------------------
# Run evaluation
# ---------------------------------------------------------

def evaluate(detector, samples):
    predictions = []
    unsupported = []

    supported_labels = set(BERT_LABELS.values())

    print("\nStarting evaluation...")
    print(f"Total input samples: {len(samples)}")

    for index, sample in enumerate(samples, start=1):
        expected = sample["expected"]
        text = sample["text"]

        if expected not in supported_labels:
            unsupported.append({
                "expected": expected,
                "text": text,
                "reason": "Expected label is not in BERT label set",
            })
            continue

        candidates = detector._predict_bert_all(text)

        if not candidates:
            raise RuntimeError(
                f"No prediction returned for: {text}"
            )

        best = candidates[0]
        second = candidates[1] if len(candidates) > 1 else None

        predicted = best["label"]
        confidence = best["confidence"]

        second_confidence = (
            second["confidence"] if second else 0.0
        )

        margin = confidence - second_confidence

        correct = expected == predicted

        predictions.append({
            "expected_label": expected,
            "predicted_label": predicted,
            "correct": correct,
            "confidence": confidence,
            "second_label": (
                second["label"] if second else ""
            ),
            "second_confidence": second_confidence,
            "margin": margin,
            "text": text,
        })

        status = "PASS" if correct else "FAIL"

        print(
            f"[{index}/{len(samples)}] {status} | "
            f"Expected: {expected} | "
            f"Predicted: {predicted} | "
            f"Confidence: {confidence:.4f}"
        )

    return predictions, unsupported


# ---------------------------------------------------------
# Calculate classification metrics
# ---------------------------------------------------------

def calculate_metrics(predictions):
    labels = sorted({
        row["expected_label"] for row in predictions
    } | {
        row["predicted_label"] for row in predictions
    })

    matrix = {
        expected: Counter()
        for expected in labels
    }

    for row in predictions:
        matrix[row["expected_label"]][
            row["predicted_label"]
        ] += 1

    report = []

    for label in labels:
        true_positive = matrix[label][label]

        false_positive = sum(
            matrix[other][label]
            for other in labels
            if other != label
        )

        false_negative = sum(
            matrix[label][other]
            for other in labels
            if other != label
        )

        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive else 0.0
        )

        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative else 0.0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        support = sum(matrix[label].values())

        report.append({
            "language": label,
            "support": support,
            "correct": true_positive,
            "accuracy": (
                true_positive / support if support else 0.0
            ),
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
        })

    return labels, matrix, report


# ---------------------------------------------------------
# Export results
# ---------------------------------------------------------

def export_predictions(predictions):
    fields = [
        "expected_label",
        "predicted_label",
        "correct",
        "confidence",
        "second_label",
        "second_confidence",
        "margin",
        "text",
    ]

    with PREDICTIONS_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(predictions)


def export_report(report):
    fields = [
        "language",
        "support",
        "correct",
        "accuracy",
        "precision",
        "recall",
        "f1_score",
    ]

    with REPORT_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for row in report:
            formatted = row.copy()

            for metric in (
                "accuracy", "precision", "recall", "f1_score"
            ):
                formatted[metric] = round(
                    formatted[metric], 4
                )

            writer.writerow(formatted)


def export_confusion_matrix(labels, matrix):
    with CONFUSION_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["expected/predicted"] + labels)

        for expected in labels:
            writer.writerow([
                expected
            ] + [
                matrix[expected][predicted]
                for predicted in labels
            ])


def export_unsupported(unsupported):
    if not unsupported:
        return

    path = DATA_DIR / "unsupported_labels.csv"

    with path.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["expected", "text", "reason"]
        )
        writer.writeheader()
        writer.writerows(unsupported)


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

def main():
    create_dataset_if_missing()

    samples = read_dataset()

    print("\nLoading IndicLID-BERT...")
    detector = load_bert_only()

    try:
        predictions, unsupported = evaluate(
            detector, samples
        )

        if not predictions:
            raise RuntimeError(
                "No supported samples were available for evaluation."
            )

        labels, matrix, report = calculate_metrics(
            predictions
        )

        correct = sum(
            row["correct"] for row in predictions
        )

        total = len(predictions)
        accuracy = correct / total

        export_predictions(predictions)
        export_report(report)
        export_confusion_matrix(labels, matrix)
        export_unsupported(unsupported)

        print("\n" + "=" * 65)
        print("OVERALL EVALUATION")
        print("=" * 65)

        print(f"Correct predictions: {correct}")
        print(f"Incorrect predictions: {total - correct}")
        print(f"Evaluated samples: {total}")
        print(f"Accuracy: {accuracy * 100:.2f}%")
        print(f"Unsupported samples: {len(unsupported)}")

        print("\nLANGUAGE-WISE RESULTS")

        for row in report:
            print(
                f"{row['language']:12} "
                f"{row['correct']}/{row['support']} "
                f"Accuracy: {row['accuracy'] * 100:.2f}% "
                f"Precision: {row['precision']:.3f} "
                f"Recall: {row['recall']:.3f} "
                f"F1: {row['f1_score']:.3f}"
            )

        print("\nFILES GENERATED")
        print(PREDICTIONS_FILE)
        print(REPORT_FILE)
        print(CONFUSION_FILE)

        if unsupported:
            print(DATA_DIR / "unsupported_labels.csv")

    finally:
        detector.unload_bert()
        del detector
        gc.collect()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
