import pytest

from finsight.processing import Block, chunk_blocks, extract_html


def test_html_sections_and_text():
    blocks = extract_html(b"<html><script>ignored</script><p>Item 1A. Risk Factors</p><p>Demand may fall.</p></html>")
    assert blocks[-1].section == "Item 1A. Risk Factors"
    assert "ignored" not in " ".join(b.text for b in blocks)


def test_chunk_overlap_and_locations():
    blocks = [Block("one two three four five six seven", "Risk", "page 2")]
    chunks = chunk_blocks(blocks, "doc", size=4, overlap=2)
    assert [c["text"] for c in chunks] == ["one two three four", "three four five six", "five six seven"]
    assert all(c["location"] == "page 2" and c["document_id"] == "doc" for c in chunks)
    assert len({c["id"] for c in chunks}) == 3
    assert chunk_blocks(blocks, "doc", 4, 2) == chunks


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_blocks([], "doc", size=4, overlap=4)


def test_pdf_pages_remain_separate():
    chunks = chunk_blocks([Block("First page", "PDF", "page 1"), Block("Second page", "PDF", "page 2")], "doc")
    assert [c["location"] for c in chunks] == ["page 1", "page 2"]
