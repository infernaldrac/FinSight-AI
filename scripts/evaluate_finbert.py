"""Evaluate FinBERT on human labeled Financial PhraseBank sentences.

Financial PhraseBank: Malo et al., 2014, CC BY NC SA 3.0.
FinBERT was trained on PhraseBank, so this is a smoke check, not an independent test.
"""
import argparse
import io
import json
import random
import zipfile
from collections import Counter

import requests

from finsight.config import DATA_DIR
from finsight.intelligence import finbert

URL = "https://huggingface.co/datasets/takala/financial_phrasebank/resolve/main/data/FinancialPhraseBank-v1.0.zip"


def load():
    path = DATA_DIR / "evaluation" / "phrasebank.zip"
    if not path.exists():
        response = requests.get(URL, timeout=60)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
    with zipfile.ZipFile(io.BytesIO(path.read_bytes())) as archive:
        name = next(n for n in archive.namelist() if n.endswith("Sentences_AllAgree.txt"))
        lines = archive.read(name).decode("latin-1").splitlines()
    return [line.rsplit("@", 1) for line in lines if "@" in line]


def evaluate(per_class=20):
    data = load()
    rng = random.Random(42)
    sample = []
    for label in ("positive", "neutral", "negative"):
        group = [(text, tag) for text, tag in data if tag == label]
        sample.extend(rng.sample(group, min(per_class, len(group))))
    model = finbert()
    predictions = model([t for t, _ in sample], batch_size=16)
    matrix = Counter((gold, pred["label"].lower()) for (_, gold), pred in zip(sample, predictions))
    correct = sum(n for (gold, pred), n in matrix.items() if gold == pred)
    per_class_metrics = {}
    for label in ("positive", "neutral", "negative"):
        tp = matrix[label, label]
        fp = sum(n for (gold, pred), n in matrix.items() if pred == label and gold != label)
        fn = sum(n for (gold, pred), n in matrix.items() if gold == label and pred != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class_metrics[label] = {"precision": precision, "recall": recall, "f1": f1, "support": tp + fn}
    return {"dataset": "Financial PhraseBank AllAgree", "seed": 42, "examples": len(sample),
            "accuracy": correct / len(sample), "macro_f1": sum(m["f1"] for m in per_class_metrics.values()) / 3,
            "per_class": per_class_metrics, "confusion": {f"{a} -> {b}": n for (a, b), n in matrix.items()},
            "limitation": "FinBERT was trained on PhraseBank; overlap may inflate results."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-class", type=int, default=20)
    args = parser.parse_args()
    result = evaluate(args.per_class)
    path = DATA_DIR / "evaluation" / "finbert.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result)
