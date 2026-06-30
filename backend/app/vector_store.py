from qdrant_client import QdrantClient, models
from qdrant_client.models import Distance, VectorParams, SparseVectorParams
from app.config import settings
from app.rbac import allowed_collections

DENSE_NAME = "dense"
SPARSE_NAME = "sparse"

_client = None

def client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=settings.qdrant_url)
    return _client

def make_role_filter(role: str) -> models.Filter:
    return models.Filter(
        must=[
            models.FieldCondition(key="access_roles", match=models.MatchAny(any=[role])),
            models.FieldCondition(key="collection", match=models.MatchAny(any=allowed_collections(role))),
        ]
    )

def ensure_collection(vector_size: int = 384):
    c = client()
    existing = [x.name for x in c.get_collections().collections]
    if settings.qdrant_collection in existing:
        c.delete_collection(settings.qdrant_collection)
    c.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config={DENSE_NAME: VectorParams(size=vector_size, distance=Distance.COSINE)},
        sparse_vectors_config={SPARSE_NAME: SparseVectorParams(index=models.SparseIndexParams(on_disk=False))},
    )

def hybrid_search(question: str, role: str, top_k_initial: int = 10) -> list[dict]:
    """Hybrid query uses Qdrant fusion with the same RBAC filter applied inside retrieval."""
    c = client()
    query_filter = make_role_filter(role)
    results = c.query_points(
        collection_name=settings.qdrant_collection,
        prefetch=[
            models.Prefetch(
                query=models.Document(text=question, model=settings.embedding_model),
                using=DENSE_NAME,
                filter=query_filter,
                limit=top_k_initial,
            ),
            models.Prefetch(
                query=models.Document(text=question, model=settings.sparse_model),
                using=SPARSE_NAME,
                filter=query_filter,
                limit=top_k_initial,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=top_k_initial,
        with_payload=True,
    )
    candidates = []
    for p in results.points:
        payload = p.payload or {}
        candidates.append({
            "id": str(p.id),
            "score": float(p.score),
            "text": payload.get("text", ""),
            "source_document": payload.get("source_document", ""),
            "section_title": payload.get("section_title", ""),
            "collection": payload.get("collection", ""),
            "chunk_type": payload.get("chunk_type", "text"),
        })
    return candidates
