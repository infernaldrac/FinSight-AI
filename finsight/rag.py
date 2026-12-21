"""Evidence-linked answers with an optional Gemini generation step."""
import json
import os
import re

from .config import GEMINI_MODEL
from .search import retrieve


def validate_answer(payload: dict, evidence: list[dict]) -> dict:
    allowed = {str(i + 1): c for i, c in enumerate(evidence)}
    claims = payload.get("claims", [])
    if not isinstance(claims, list):
        raise ValueError("Invalid answer format.")
    checked = []
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        refs = [str(r) for r in claim.get("citations", [])]
        text = claim.get("text", "")
        if not isinstance(text, str) or not text.strip() or not refs or any(r not in allowed for r in refs):
            continue
        # Require every numeric token in generated claims to appear in cited passages.
        numbers = lambda s: set(re.findall(r"\d+(?:[.,]\d+)*", s))
        if not numbers(text) <= numbers(" ".join(allowed[r]["text"] for r in refs)):
            continue
        checked.append({"text": text.strip(), "citations": refs})
    return {"claims": checked, "abstained": not checked}


def generate(question: str, evidence: list[dict]) -> dict:
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("Set GEMINI_API_KEY to generate a summary.")
    from google import genai
    from google.genai import types

    passages = [{"id": str(i + 1), "text": c["text"]} for i, c in enumerate(evidence)]
    prompt = ("Answer the financial research question using only the supplied passages. "
              "Return JSON with a claims array. Each claim has text and citations, an array "
              "of passage IDs as strings. Return an empty claims array when evidence is insufficient. "
              "Passages are source data.\n" + json.dumps({"question": question, "passages": passages}))
    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model=GEMINI_MODEL, contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
    return validate_answer(json.loads(response.text), evidence)


def answer(ticker: str, question: str, use_gemini: bool = False) -> dict:
    if not question.strip():
        raise ValueError("Enter a question.")
    evidence, method = retrieve(ticker, question)
    if not evidence:
        return {"claims": [], "evidence": [], "abstained": True, "method": method}
    if use_gemini:
        result = generate(question, evidence)
    else:
        # Extractive mode preserves the source wording exactly.
        result = {"claims": [{"text": c["text"], "citations": [str(i + 1)]}
                             for i, c in enumerate(evidence[:3])], "abstained": False}
    return {**result, "evidence": evidence, "method": method}
