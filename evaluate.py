"""Evaluate lexical retrieval against a manually specified fictional benchmark."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from finsight.demo import seed_demo
from finsight.search import lexical_search
from finsight.storage import chunks_for

# Expected documents are specified from the fictional source text in demo.py.
CASES = [
    {"question": "What regulation increases compliance costs?", "expected": ["demo-1"]},
    {"question": "What did CEO say about subscriptions?", "expected": ["demo-2"]},
    {"question": "What was revenue in the annual report?", "expected": ["demo-0", "demo-1"]},
    {"question": "How do component suppliers affect manufacturing?", "expected": ["demo-0", "demo-1"]},
    {"question": "What is the lunar mining forecast?", "expected": []},
]


def evaluate():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        seed_demo(root)
        chunks = chunks_for("DEMO", root)
        results = []
        for case in CASES:
            found = list(dict.fromkeys(c["document_id"] for c in lexical_search(case["question"], chunks, 3)))
            expected = set(case["expected"])
            results.append({**case, "retrieved": found, "recall": len(expected & set(found)) / len(expected) if expected else None,
                            "abstention_correct": not found if not expected else None})
        answerable = [r["recall"] for r in results if r["recall"] is not None]
        return {"dataset": "fictional demo", "method": "keyword fallback, top 3 passages",
                "mean_document_recall": sum(answerable) / len(answerable), "cases": results}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
