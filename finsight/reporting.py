"""Generate an evidence-linked Word research brief in memory."""
from io import BytesIO

from docx import Document

from .intelligence import risk_themes, sentiment


def make_report(company: str, docs: list[dict], chunks: list[dict]) -> bytes:
    report = Document()
    report.add_heading("FinSight AI Research Brief", 0)
    report.add_paragraph(company)
    report.add_paragraph("Research aid. Review original documents before making decisions. Themes and sentiment are automated text signals.")
    lookup = {d["id"]: d for d in docs}
    report.add_heading("Risk themes", level=1)
    seen = set()
    for risk in risk_themes(chunks):
        if risk["theme"] in seen:
            continue
        seen.add(risk["theme"])
        doc = lookup[risk["document_id"]]
        report.add_heading(risk["theme"], level=2)
        report.add_paragraph(risk["excerpt"])
        report.add_paragraph(f'{doc["form"]} · {doc["filing_date"]} · {risk["location"]}')
        if doc.get("source_url"):
            report.add_paragraph(doc["source_url"])
    if not seen:
        report.add_paragraph("No matching risk themes found.")
    report.add_heading("Management commentary", level=1)
    for item in sentiment(chunks)[:10]:
        doc = lookup[item["document_id"]]
        report.add_paragraph(f'{item["label"].title()} (word-count heuristic) · {doc["form"]} · {doc["filing_date"]}')
        report.add_paragraph(item["excerpt"])
        if doc.get("source_url"):
            report.add_paragraph(doc["source_url"])
    report.add_heading("Source documents", level=1)
    for doc in docs:
        report.add_paragraph(f'{doc["form"]} · {doc["filing_date"]} · {doc["source_type"]} {doc.get("source_url", "")}')
    buffer = BytesIO()
    report.save(buffer)
    return buffer.getvalue()
