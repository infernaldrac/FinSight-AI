"""Import Microsoft's publicly posted earnings call transcript locally."""
import re

import requests
from bs4 import BeautifulSoup

from .config import DATA_DIR
from .ingestion import store_raw
from .processing import Block, clean

MSFT_Q4_URL = "https://www.microsoft.com/en-us/investor/events/fy-2026/earnings-fy-2026-q4"


def transcript_blocks(raw: bytes) -> list[Block]:
    main = BeautifulSoup(raw, "html.parser").find("main")
    if main is None:
        raise ValueError("Transcript page has no main content.")
    paragraphs = [clean(p.get_text(" ", strip=True)) for p in main.find_all("p")]
    start = next((i for i, p in enumerate(paragraphs) if p == "Transcript"), None)
    if start is None:
        raise ValueError("Transcript heading was not found.")
    speaker = "Transcript"
    blocks = []
    for i, paragraph in enumerate(paragraphs[start + 1:], start + 1):
        if paragraph == "END":
            break
        match = re.match(r"^([A-Z][A-Z .'-]{2,60}):\s*(.*)$", paragraph)
        if match:
            speaker, paragraph = match.groups()
        if paragraph:
            blocks.append(Block(paragraph, speaker, f"transcript paragraph {i + 1}"))
    if len(blocks) < 20:
        raise ValueError("Transcript extraction returned too little text.")
    return blocks


def import_msft_transcript(root=DATA_DIR):
    response = requests.get(MSFT_Q4_URL, timeout=45)
    response.raise_for_status()
    blocks = transcript_blocks(response.content)
    doc = dict(id="msft-fy26-q4-transcript", ticker="MSFT", company="Microsoft Corporation",
               form="Transcript", filing_date="2026-07-29", period_end="2026-06-30",
               source_url=MSFT_Q4_URL, source_type="Microsoft Investor Relations",
               title="Microsoft FY 2026 Q4 earnings call")
    return store_raw(doc, response.content, "html", root, blocks=blocks)
