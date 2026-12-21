"""Import two public Microsoft 10-Ks from its investor relations download center."""
import hashlib
import html
import argparse
from io import BytesIO
from pathlib import Path

import requests
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from finsight.config import DATA_DIR
from finsight.ingestion import store_raw

FILINGS = [
    ("2024", "2024-07-30", "2024-06-30", "https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/MSFT_FY24Q4_10K"),
    ("2025", "2025-07-30", "2025-06-30", "https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/MSFT_FY25q4_10K"),
]


def import_filings(local=False):
    original_dir = DATA_DIR / "originals"
    original_dir.mkdir(parents=True, exist_ok=True)
    for year, filed, period, url in FILINGS:
        path = original_dir / f"MSFT-{year}-10K.docx"
        if local:
            raw = path.read_bytes()
        else:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            raw = response.content
        document = Document(BytesIO(raw))
        (original_dir / f"MSFT-{year}-10K.docx").write_bytes(raw)
        parts = ["<html><body>"]
        for item in document.iter_inner_content():
            if isinstance(item, Paragraph):
                parts.append(f"<p>{html.escape(item.text)}</p>")
            elif isinstance(item, Table):
                parts.append("<table>")
                for row in item.rows:
                    parts.append("<tr>" + "".join("<td>" + html.escape(c.text) + "</td>" for c in row.cells) + "</tr>")
                parts.append("</table>")
        parts.append("</body></html>")
        doc = dict(id=f"msft-ir-10k-{year}", ticker="MSFT", company="Microsoft Corporation",
                   form="10-K", filing_date=filed, period_end=period, source_url=url,
                   source_type="Microsoft investor relations", title=f"Microsoft {year} Form 10-K",
                   original_sha256=hashlib.sha256(raw).hexdigest())
        result = store_raw(doc, "".join(parts).encode(), "html")
        print(year, result["chunk_count"], "passages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="Reprocess saved originals")
    import_filings(parser.parse_args().local)
