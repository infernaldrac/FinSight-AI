from io import BytesIO
from types import SimpleNamespace

import pytest
from docx import Document

from finsight.demo import seed_demo
from finsight.ingestion import SecClient, import_upload
from finsight.intelligence import compare, guidance_statements, numeric_facts, risk_themes, sentiment
from finsight.rag import generate, validate_answer
from finsight.reporting import make_report
from finsight.search import lexical_search
from finsight.storage import chunks_for, documents


def test_demo_round_trip(tmp_path):
    seed_demo(tmp_path)
    seed_demo(tmp_path)
    docs = documents("DEMO", tmp_path)
    chunks = chunks_for("DEMO", tmp_path)
    assert len(docs) == 3
    assert all(d["status"] == "processed" for d in docs)
    assert lexical_search("supply chain", chunks)[0]["text"].lower().find("supply chain") >= 0
    assert lexical_search("xylophone quantum zebras", chunks) == []
    assert risk_themes(chunks)
    assert numeric_facts(chunks)
    assert guidance_statements(chunks)
    assert sentiment(chunks)
    assert Document(BytesIO(make_report("Demo", docs, chunks))).paragraphs
    first = [c for c in chunks if c["document_id"] == "demo-0"]
    second = [c for c in chunks if c["document_id"] == "demo-1"]
    assert "Regulation" in compare(first, second)["added_themes"]


def test_upload_deduplicates(tmp_path):
    for _ in range(2):
        import_upload("MSFT", b"Management expects growth.", "txt", "Test", "2025-01-01", tmp_path)
    assert len(documents("MSFT", tmp_path)) == 1
    with pytest.raises(ValueError):
        import_upload("BAD", b"text", "txt", "Test", "2025-01-01", tmp_path)


def test_citation_validation():
    evidence = [{"text": "Revenue was $820 million."}]
    payload = {"claims": [{"text": "Revenue was $820 million.", "citations": ["1"]},
                          {"text": "Revenue was $999 million.", "citations": ["1"]},
                          {"text": "Invented", "citations": ["8"]}]}
    result = validate_answer(payload, evidence)
    assert len(result["claims"]) == 1
    assert validate_answer({"claims": []}, evidence)["abstained"]


def test_sec_requires_contact():
    with pytest.raises(ValueError):
        SecClient("FinSight")


def test_gemini_adapter_validates_response(monkeypatch):
    from google import genai

    def response(**kwargs):
        return SimpleNamespace(text='{"claims":[{"text":"Revenue was $820 million.","citations":["1"]}]}')

    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder")
    monkeypatch.setattr(genai, "Client", lambda **kwargs: SimpleNamespace(
        models=SimpleNamespace(generate_content=response)))
    result = generate("What was revenue?", [{"text": "Revenue was $820 million."}])
    assert result["claims"][0]["citations"] == ["1"]


def test_pdf_import_preserves_page(tmp_path):
    import pymupdf

    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((72, 72), "Management expects growth.")
        raw = pdf.tobytes()
    import_upload("MSFT", raw, "pdf", "Example", "2025-01-01", tmp_path)
    assert chunks_for("MSFT", tmp_path)[0]["location"] == "page 1"
