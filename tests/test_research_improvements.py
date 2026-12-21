from finsight.processing import extract_html
from finsight.search import lexical_search, sufficient_match
from finsight.transcripts import transcript_blocks


def test_table_rows_keep_year_context():
    blocks = extract_html(b"<table><tr><th></th><th>2025</th><th>2024</th></tr>"
                          b"<tr><td>Revenue</td><td>$</td><td>281724</td><td>245122</td></tr></table>")
    assert any("2025 / 2024" in b.text and "Revenue | 281724 | 245122" in b.text for b in blocks)


def test_transcript_speakers_and_stop():
    raw = ("<main><p>Transcript</p><p>MANAGER: Opening remarks.</p>" +
           "<p>Additional discussion of results.</p>" * 20 + "<p>END</p><p>Footer</p></main>").encode()
    blocks = transcript_blocks(raw)
    assert len(blocks) == 21
    assert all(b.section == "MANAGER" for b in blocks)
    assert not any("Footer" in b.text for b in blocks)


def test_abstains_for_missing_year_and_unrelated_question():
    chunk = {"text": "Revenue increased in 2025 due to cloud demand.", "section": "Results"}
    assert sufficient_match("What drove revenue in 2025?", chunk, 0.8)
    assert not sufficient_match("What drove revenue in 2024?", chunk, 0.8)
    assert not sufficient_match("What is the lunar mining forecast?", chunk, 0.8)
    assert not lexical_search("What drove revenue in 2024?", [chunk])
