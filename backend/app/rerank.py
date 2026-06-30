from functools import lru_cache
from app.config import settings

@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(settings.reranker_model)

def rerank(question: str, candidates: list[dict], top_k: int = 3) -> list[dict]:
    if not candidates:
        return []
    pairs = [(question, c["text"]) for c in candidates]
    scores = _model().predict(pairs).tolist()
    for c, s in zip(candidates, scores):
        c["rerank_score"] = float(s)
    candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
    return candidates[:top_k]
