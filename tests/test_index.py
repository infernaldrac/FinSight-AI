import numpy as np

from finsight.demo import seed_demo
from finsight import search


class ToyEmbedder:
    def encode(self, texts, **kwargs):
        return np.array([[1.0, float("demand" in t.lower()), float("supply" in t.lower())]
                         for t in texts], dtype=np.float32)


def test_persistent_index_round_trip(tmp_path, monkeypatch):
    seed_demo(tmp_path)
    monkeypatch.setattr(search, "embedder", lambda: ToyEmbedder())
    count = search.index_company("DEMO", tmp_path)
    assert count > 0
    hits, method = search.retrieve("DEMO", "demand", root=tmp_path)
    assert method == "Semantic"
    assert hits and "demand" in hits[0]["text"].lower()
    assert search.index_company("DEMO", tmp_path) == count
