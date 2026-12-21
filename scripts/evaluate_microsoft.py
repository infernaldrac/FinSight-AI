"""Check whether retrieved passages contain source-checked reference values."""
import json
from pathlib import Path

from finsight.search import retrieve


def evaluate():
    references = json.loads(Path("docs/microsoft_reference_questions.json").read_text(encoding="utf-8"))
    results = []
    for item in references:
        passages, method = retrieve("MSFT", item["question"])
        value = item["answer"].replace(",", "")
        found = any(value in p["text"].replace(",", "") for p in passages)
        results.append({"question": item["question"], "value_found_in_top_5": found, "method": method})
    return results


if __name__ == "__main__":
    results = evaluate()
    print(json.dumps(results, indent=2))
    print(f'{sum(r["value_found_in_top_5"] for r in results)}/{len(results)} values found')
