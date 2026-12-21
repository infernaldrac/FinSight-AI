"""Evidence-linked financial themes, text signals and period comparisons."""
from difflib import SequenceMatcher
from functools import lru_cache
import re
import os

THEMES = {
    "Competition": ("competition", "competitive", "competitor"),
    "Regulation": ("regulation", "regulatory", "legislation", "antitrust"),
    "Supply chain": ("supply chain", "supplier", "manufacturing", "shortage"),
    "Customer trust": ("customer trust", "privacy", "reputation"),
    "Demand and economy": ("demand", "recession", "economic", "inflation"),
    "Financial markets": ("currency", "interest rate", "liquidity", "foreign exchange"),
}


def risk_themes(chunks: list[dict]) -> list[dict]:
    results = []
    for chunk in chunks:
        text = chunk["text"]
        for theme, terms in THEMES.items():
            if any(term in text.lower() for term in terms):
                results.append({"theme": theme, "excerpt": text, "chunk_id": chunk["id"],
                                "document_id": chunk["document_id"], "location": chunk["location"]})
    return results


def numeric_facts(chunks: list[dict]) -> list[dict]:
    pattern = re.compile(r"(?:\$\s?\d[\d,.]*(?:\s?(?:billion|million|trillion))?|\b\d+(?:\.\d+)?\s?%)", re.I)
    return [{"value": m.group(), "excerpt": c["text"], "chunk_id": c["id"]}
            for c in chunks for m in pattern.finditer(c["text"])]


def guidance_statements(chunks: list[dict]) -> list[dict]:
    return [{"text": sentence, "chunk_id": c["id"], "document_id": c["document_id"]}
            for c in chunks for sentence in re.split(r"(?<=[.!?])\s+", c["text"])
            if re.search(r"\b(we expect|we anticipate|outlook|guidance)\b", sentence, re.I)]


def commentary(chunks: list[dict]) -> list[dict]:
    return [c for c in chunks if any(w in c["text"].lower() for w in
            ("management", "we expect", "we anticipate", "outlook", "guidance"))]


@lru_cache(maxsize=1)
def finbert():
    from transformers import pipeline
    return pipeline("text-classification", model=os.getenv("FINBERT_MODEL", "ProsusAI/finbert"), truncation=True)


def sentiment(chunks: list[dict], use_finbert: bool = False) -> list[dict]:
    results = []
    for c in commentary(chunks):
        if use_finbert:
            prediction = finbert()(c["text"])[0]
            label, score = prediction["label"].lower(), float(prediction["score"])
        else:
            words = set(re.findall(r"\w+", c["text"].lower()))
            positive = len(words & {"growth", "improved", "strong", "increased", "positive"})
            negative = len(words & {"decline", "weak", "decreased", "loss", "negative"})
            label = "positive" if positive > negative else "negative" if negative > positive else "neutral"
            score = None
        results.append({"label": label, "confidence": score, "excerpt": c["text"],
                        "chunk_id": c["id"], "document_id": c["document_id"],
                        "method": "FinBERT" if use_finbert else "Word-count heuristic"})
    return results


def compare(old: list[dict], new: list[dict]) -> dict:
    old_themes = {r["theme"] for r in risk_themes(old)}
    new_themes = {r["theme"] for r in risk_themes(new)}
    # Compare chunk fingerprints to keep comparisons bounded for long filings.
    import hashlib
    fingerprint = lambda c: hashlib.sha256(c["text"].encode()).hexdigest()
    matcher = SequenceMatcher(None, [fingerprint(c) for c in old], [fingerprint(c) for c in new], autojunk=False)
    sentences = lambda chunks: list(dict.fromkeys(s.strip() for c in chunks
        for s in re.split(r"(?<=[.!?])\s+", c["text"]) if len(s.strip()) > 30))
    before, after = sentences(old), sentences(new)
    before_set, after_set = set(before), set(after)
    return {"added_themes": sorted(new_themes - old_themes),
            "removed_themes": sorted(old_themes - new_themes),
            "shared_themes": sorted(old_themes & new_themes),
            "added_sentences": [s for s in after if s not in before_set][:10],
            "removed_sentences": [s for s in before if s not in after_set][:10],
            "chunk_similarity": matcher.ratio()}
