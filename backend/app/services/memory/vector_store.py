"""
Vector storage abstraction: real Qdrant (matches the original tech
stack spec) with an in-process numpy fallback requiring zero extra
services — same "auto" pattern as the LLM provider layer.

The in-memory store does NOT persist across process restarts. That's
an acceptable, documented tradeoff for the zero-infrastructure default;
anyone who needs durable organizational memory across restarts sets
QDRANT_URL and gets the real thing with no code change.
"""
import uuid
from abc import ABC, abstractmethod
from typing import NamedTuple


class SearchHit(NamedTuple):
    id: str
    score: float


class VectorStore(ABC):
    @abstractmethod
    def upsert(self, id: str, vector: list[float]) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(self, query_vector: list[float], top_k: int) -> list[SearchHit]:
        raise NotImplementedError


class InMemoryVectorStore(VectorStore):
    def __init__(self):
        self._vectors: dict[str, list[float]] = {}

    def upsert(self, id: str, vector: list[float]) -> None:
        self._vectors[id] = vector

    def search(self, query_vector: list[float], top_k: int) -> list[SearchHit]:
        import numpy as np

        if not self._vectors:
            return []

        ids = list(self._vectors.keys())
        matrix = np.array([self._vectors[i] for i in ids])
        query = np.array(query_vector)

        query_norm = np.linalg.norm(query)
        matrix_norms = np.linalg.norm(matrix, axis=1)
        denom = matrix_norms * query_norm
        denom[denom == 0] = 1e-9  # avoid divide-by-zero for zero vectors
        scores = (matrix @ query) / denom

        top_indices = np.argsort(-scores)[:top_k]
        return [SearchHit(id=ids[i], score=float(scores[i])) for i in top_indices]


class QdrantVectorStore(VectorStore):
    def __init__(self, url: str, collection: str, dim: int):
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams

        self._client = QdrantClient(url=url)
        self._collection = collection

        existing = [c.name for c in self._client.get_collections().collections]
        if collection not in existing:
            self._client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
            )

    def upsert(self, id: str, vector: list[float]) -> None:
        from qdrant_client.models import PointStruct

        # Qdrant point IDs must be UUID or unsigned int; our memory entry
        # IDs are already UUIDs, so this is a straight passthrough.
        self._client.upsert(
            collection_name=self._collection,
            points=[PointStruct(id=id, vector=vector, payload={})],
        )

    def search(self, query_vector: list[float], top_k: int) -> list[SearchHit]:
        results = self._client.query_points(
            collection_name=self._collection,
            query=query_vector,
            limit=top_k,
        ).points
        return [SearchHit(id=str(r.id), score=r.score) for r in results]


_store_instance: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _store_instance
    if _store_instance is not None:
        return _store_instance

    from app.core.config import settings
    from app.core.logging_config import get_logger
    from app.services.memory.embeddings import EMBEDDING_DIM

    logger = get_logger(__name__)

    if settings.QDRANT_URL:
        try:
            _store_instance = QdrantVectorStore(
                url=settings.QDRANT_URL,
                collection=settings.QDRANT_COLLECTION,
                dim=EMBEDDING_DIM,
            )
            logger.info("memory.vector_store_selected", store="qdrant", url=settings.QDRANT_URL)
            return _store_instance
        except Exception as exc:  # noqa: BLE001
            logger.error("memory.qdrant_init_failed", error=str(exc))
            logger.info("memory.vector_store_selected", store="in_memory", reason="qdrant init failed")
            _store_instance = InMemoryVectorStore()
            return _store_instance

    logger.info("memory.vector_store_selected", store="in_memory", reason="QDRANT_URL not set")
    _store_instance = InMemoryVectorStore()
    return _store_instance
