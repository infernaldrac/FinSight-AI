"""Semantic indexing and a dependency-light lexical fallback."""
import math
import re
from collections import Counter
from functools import lru_cache

from .config import DATA_DIR, EMBEDDING_MODEL
from .storage import chunks_for

STOP = set("the a an is are was were be been of for to in and what how does did about on with its from it this that company which who why main explain tell me please".split())


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def lexical_search(question: str, chunks: list[dict], k: int = 5) -> list[dict]:
    query = set(tokens(question))
    ranked = []
    for chunk in chunks:
        counts = Counter(tokens(chunk["text"] + " " + chunk["section"]))
        if (not query or len(query & counts.keys()) / len(query) < 0.5
                or not requested_years_present(question, chunk)):
            continue
        score = sum(math.log1p(counts[t]) for t in query if counts[t])
        if score > 0:
            ranked.append({**chunk, "score": score})
    return sorted(ranked, key=lambda c: c["score"], reverse=True)[:k]


def requested_years_present(question: str, chunk: dict) -> bool:
    years = set(re.findall(r"\b(?:19|20)\d{2}\b", question))
    available = set(re.findall(r"\b(?:19|20)\d{2}\b", chunk["text"] + " " + chunk["section"]))
    return years <= available


def sufficient_match(question: str, chunk: dict, similarity: float) -> bool:
    """Conservative retrieval gate. Thresholds require validation on real questions."""
    query = set(tokens(question))
    overlap = query & set(tokens(chunk["text"] + " " + chunk["section"]))
    return bool(query and requested_years_present(question, chunk)
                and similarity >= 0.42 and len(overlap) >= min(2, len(query))
                and len(overlap) / len(query) >= 0.50)


@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL)


def collection(root=DATA_DIR):
    import chromadb
    import hashlib
    root.mkdir(parents=True, exist_ok=True)
    name = "finsight_" + hashlib.sha256(EMBEDDING_MODEL.encode()).hexdigest()[:16]
    return chromadb.PersistentClient(path=str(root / "vector_store")).get_or_create_collection(
        name=name, embedding_function=None, metadata={"hnsw:space": "cosine"})


def index_company(ticker: str, root=DATA_DIR):
    chunks = chunks_for(ticker, root)
    if not chunks:
        raise ValueError("Import documents before indexing.")
    col = collection(root)
    # Encode before replacing the previous index so a model download failure leaves it usable.
    vectors = embedder().encode([c["text"] for c in chunks], batch_size=32, show_progress_bar=False).tolist()
    col.delete(where={"ticker": ticker})
    for start in range(0, len(chunks), 256):
        batch = chunks[start:start + 256]
        col.upsert(ids=[c["id"] for c in batch], documents=[c["text"] for c in batch],
                   embeddings=vectors[start:start + 256],
                   metadatas=[{"ticker": ticker, "document_id": c["document_id"]} for c in batch])
    return len(chunks)


def retrieve(ticker: str, question: str, k: int = 5, root=DATA_DIR) -> tuple[list[dict], str]:
    chunks = chunks_for(ticker, root)
    if not chunks:
        return [], "No documents"
    if (root / "vector_store").exists():
        col = collection(root)
        indexed = col.get(where={"ticker": ticker}, include=[])["ids"]
        current = {c["id"]: c for c in chunks}
        # A stale index must never silently omit newly imported documents.
        if set(indexed) == set(current) and indexed:
            vector = embedder().encode([question]).tolist()
            result = col.query(query_embeddings=vector, n_results=min(k, len(indexed)),
                               where={"ticker": ticker}, include=["distances"])
            hits = [{**current[i], "score": 1 - d} for i, d in zip(result["ids"][0], result["distances"][0])]
            return [c for c in hits if sufficient_match(question, c, c["score"])], "Semantic"
    return lexical_search(question, chunks, k), "Keyword fallback"
