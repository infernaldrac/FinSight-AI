"""Extract traceable text blocks and overlapping chunks."""
from dataclasses import dataclass
import hashlib
import re

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class Block:
    text: str
    section: str
    location: str


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def extract_html(raw: bytes) -> list[Block]:
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style", "noscript", "head"]):
        tag.decompose()
    # Keep table rows together and carry year headings into each row.
    for table in reversed(soup.find_all("table")):
        rows = []
        for tr in table.find_all("tr"):
            if tr.find_parent("table") is not table:
                continue
            cells = [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"], recursive=False)]
            cells = [cell for cell in cells if cell and cell not in ("$", "|", "%")]
            if cells:
                rows.append(cells)
        years = next((r for r in rows[:4] if sum(bool(re.fullmatch(r"20\d{2}", c)) for c in r) >= 2), [])
        replacement = soup.new_tag("div")
        for row in rows:
            line = soup.new_tag("p")
            context = " / ".join(years) + " | " if years and row != years else ""
            line.string = "Table row: " + context + " | ".join(row)
            replacement.append(line)
        table.replace_with(replacement)
    # SEC filings often repeat headings in a table of contents. The last
    # occurrence before a body passage becomes its approximate section label.
    pattern = re.compile(r"^item\s+(1a|1b|1c|[1-9]|1[0-6]|7a)(?:[.\s:–-]+)(.{0,100})$", re.I)
    section = "Filing text"
    blocks = []
    for i, line in enumerate(soup.get_text("\n", strip=True).splitlines(), 1):
        line = clean(line)
        match = pattern.match(line)
        if match and len(line) < 120:
            section = line
        if line:
            blocks.append(Block(line, section, f"text line {i}"))
    return blocks


def extract_pdf(raw: bytes) -> list[Block]:
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as pdf:
        return [Block(clean(page.get_text()), "PDF", f"page {i + 1}")
                for i, page in enumerate(pdf) if clean(page.get_text())]


def chunk_blocks(blocks: list[Block], document_id: str, size: int = 220,
                 overlap: int = 40) -> list[dict]:
    if size < 2 or not 0 <= overlap < size:
        raise ValueError("Chunk size must exceed overlap")
    # Group adjacent blocks by section and location for traceable excerpts.
    groups: list[tuple[str, str, list[str], list[str]]] = []
    for block in blocks:
        words = clean(block.text).split()
        if not words:
            continue
        if (groups and groups[-1][0] == block.section
                and (not block.location.startswith("page ") or groups[-1][1] == block.location)):
            groups[-1][2].extend(words)
            groups[-1][3].extend([block.location] * len(words))
        else:
            groups.append((block.section, block.location, words, [block.location] * len(words)))
    chunks = []
    for section, location, words, locations in groups:
        for start in range(0, len(words), size - overlap):
            content = " ".join(words[start:start + size])
            index = len(chunks)
            digest = hashlib.sha256(f"{document_id}:{index}:{content}".encode()).hexdigest()
            chunks.append(dict(id=digest, document_id=document_id, text=content,
                               section=section, location=locations[start], chunk_index=index))
            if start + size >= len(words):
                break
    return chunks
