"""SEC submissions and local document ingestion."""

import hashlib
import os
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests

from .config import COMPANIES, DATA_DIR
from .processing import Block, chunk_blocks, extract_html, extract_pdf
from .storage import save_document


class SecClient:
    def __init__(self, user_agent: str | None = None):
        self.agent = user_agent or os.getenv("SEC_USER_AGENT", "")
        if not re.search(r"[^\s@]+@[^\s@]+\.[^\s@]+", self.agent):
            raise ValueError("Set SEC_USER_AGENT to an application name and your contact email in .env.")
        self.session = requests.Session()
        self.session.headers["User-Agent"] = self.agent
        self.last_request = 0.0

    def fetch(self, url: str) -> bytes:
        for attempt in range(4):
            time.sleep(max(0, 0.25 - (time.monotonic() - self.last_request)))
            response = self.session.get(url, timeout=45)
            self.last_request = time.monotonic()
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            response.raise_for_status()
            return response.content
        raise RuntimeError("SEC request failed")

    def filings(self, ticker: str, limit: int = 2) -> list[dict]:
        import json

        if ticker not in COMPANIES or not 1 <= limit <= 20:
            raise ValueError("Choose a supported ticker and a limit between 1 and 20.")
        cik, name = COMPANIES[ticker]
        data = json.loads(self.fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
        recent = data["filings"]["recent"]
        result = []
        for i, form in enumerate(recent["form"]):
            if form not in ("10-K", "10-Q"):
                continue
            accession = recent["accessionNumber"][i]
            primary = recent["primaryDocument"][i]
            if not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession) or not primary:
                continue
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{quote(primary, safe='/')}"
            result.append(dict(id=accession, ticker=ticker, company=name, form=form,
                               filing_date=recent["filingDate"][i],
                               period_end=(recent.get("reportDate") or [""] * len(recent["form"]))[i],
                               source_url=url, source_type="SEC"))
            if len(result) >= limit:
                break
        return result

    def ingest(self, ticker: str, limit: int = 2, root: Path = DATA_DIR) -> list[dict]:
        result = []
        for doc in self.filings(ticker, limit):
            raw = self.fetch(doc["source_url"])
            result.append(store_raw(doc, raw, "html", root))
        return result


def store_raw(doc: dict, raw: bytes, kind: str, root: Path = DATA_DIR,
              blocks: list[Block] | None = None) -> dict:
    if kind not in ("html", "pdf", "txt") or not raw:
        raise ValueError("Provide a nonempty HTML, PDF or text document.")
    if len(raw) > 50 * 1024 * 1024:
        raise ValueError("Document exceeds the 50 MB limit.")
    checksum = hashlib.sha256(raw).hexdigest()
    if blocks is None:
        if kind == "html":
            blocks = extract_html(raw)
        elif kind == "pdf":
            blocks = extract_pdf(raw)
        else:
            blocks = [Block(raw.decode("utf-8-sig"), "Transcript", "text")]
    chunks = chunk_blocks(blocks, doc["id"])
    if not chunks:
        raise ValueError("No text could be extracted. Scanned PDFs require OCR before import.")
    directory = root / "raw"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{checksum}.{kind}"
    path.write_bytes(raw)
    doc = {**doc, "checksum": checksum, "local_path": str(path), "status": "processed", "chunk_count": len(chunks)}
    save_document(doc, chunks, root)
    return doc


def import_upload(ticker: str, raw: bytes, kind: str, title: str, filing_date: str,
                  root: Path = DATA_DIR) -> dict:
    if ticker not in COMPANIES:
        raise ValueError("Unsupported company.")
    date.fromisoformat(filing_date)
    digest = hashlib.sha256(raw).hexdigest()
    doc = dict(id=f"upload-{ticker}-{digest}", ticker=ticker, company=COMPANIES[ticker][1],
               form="Transcript" if kind == "txt" else "Uploaded PDF", filing_date=filing_date,
               period_end="", source_url="", source_type="User supplied", title=title)
    return store_raw(doc, raw, kind, root)
