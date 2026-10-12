import math
from pathlib import Path

from llm_client import embed

KNOWLEDGE_FILE = Path(__file__).parent / "knowledge.md"
_index = None


def _load_chunks() -> list[str]:
    text = KNOWLEDGE_FILE.read_text(encoding="utf-8")
    return ["## " + part.strip() for part in text.split("\n## ")[1:]]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def _get_index():
    global _index
    if _index is None:
        chunks = _load_chunks()
        vectors = embed(["search_document: " + c for c in chunks])
        _index = list(zip(chunks, vectors))
    return _index


def retrieve(question: str, k: int = 3) -> list[str]:
    query_vector = embed(["search_query: " + question])[0]
    ranked = sorted(_get_index(), key=lambda item: _cosine(query_vector, item[1]), reverse=True)
    return [chunk for chunk, _ in ranked[:k]]