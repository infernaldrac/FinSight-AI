"""Evaluate passage retrieval on expert annotated FinQA test examples.

FinQA by Chen et al. (2021), CC BY 4.0 according to the project site.
Downloaded data stays in the local data directory.
"""
import argparse
import json
import random
from pathlib import Path

import requests

from finsight.config import DATA_DIR
from finsight.search import embedder, lexical_search, sufficient_match

URL = "https://raw.githubusercontent.com/czyssrs/FinQA/0f16e2867befa6840783e58be38c9efb9229d742/dataset/test.json"


def load_data():
    path = DATA_DIR / "evaluation" / "finqa-test.json"
    if not path.exists():
        response = requests.get(URL, timeout=60)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
    return json.loads(path.read_text(encoding="utf-8"))


def passages(example):
    result = []
    for i, text in enumerate(example["pre_text"] + example["post_text"]):
        result.append({"id": f"text_{i}", "text": text, "section": "Text"})
    table = example["table"]
    header = " | ".join(str(v) for v in table[0]) if table else ""
    for i, row in enumerate(table):
        result.append({"id": f"table_{i}", "text": header + " | " + " | ".join(map(str, row)), "section": "Table"})
    return result


def run(limit=60, semantic=False):
    data = load_data()
    random.Random(42).shuffle(data)
    records = []
    for example in data[:limit]:
        chunks = passages(example)
        gold = set(example["qa"]["gold_inds"]) & {c["id"] for c in chunks}
        if not gold:
            continue
        question = example["qa"]["question"]
        if semantic:
            import numpy as np
            vectors = embedder().encode([c["text"] for c in chunks], normalize_embeddings=True, show_progress_bar=False)
            query = embedder().encode([question], normalize_embeddings=True, show_progress_bar=False)[0]
            scores = np.asarray(vectors) @ query
            ranked = sorted(({**c, "score": float(s)} for c, s in zip(chunks, scores)), key=lambda c: c["score"], reverse=True)[:5]
            accepted = [c for c in ranked if sufficient_match(question, c, c["score"])]
        else:
            ranked = lexical_search(question, chunks, 5)
            accepted = ranked
        found = {c["id"] for c in accepted}
        records.append({"id": example["id"], "recall": len(gold & found) / len(gold), "accepted": bool(found)})
    return {"dataset": "FinQA public test", "seed": 42, "mode": "semantic gated" if semantic else "keyword",
            "evaluated": len(records), "mean_evidence_recall_at_5": sum(r["recall"] for r in records) / len(records),
            "accepted": sum(r["accepted"] for r in records), "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--semantic", action="store_true")
    args = parser.parse_args()
    result = run(args.limit, args.semantic)
    path = DATA_DIR / "evaluation" / ("finqa-semantic.json" if args.semantic else "finqa-keyword.json")
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print({k: v for k, v in result.items() if k != "records"})
