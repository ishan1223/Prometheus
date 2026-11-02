"""
Text-to-vector embeddings. Defaults to a deterministic hashing embedder;
set EMBEDDING_PROVIDER=fastembed to use BAAI/bge-small-en-v1.5 (~130MB download).
Both output EMBEDDING_DIM-length vectors.
"""
import hashlib
import math
import re
from abc import ABC, abstractmethod

EMBEDDING_DIM = 384


class Embedder(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


class HashingEmbedder(Embedder):
    _TOKEN_RE = re.compile(r"[a-z0-9]+")

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIM
        tokens = self._TOKEN_RE.findall(text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(v * v for v in vector))
        if norm == 0:
            return vector
        return [v / norm for v in vector]


class FastEmbedEmbedder(Embedder):
    _MODEL_NAME = "BAAI/bge-small-en-v1.5"  # 384-dim, matches EMBEDDING_DIM

    def __init__(self):
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name=self._MODEL_NAME)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [vec.tolist() for vec in self._model.embed(texts)]


_embedder_instance: Embedder | None = None


def get_embedder() -> Embedder:
    global _embedder_instance
    if _embedder_instance is not None:
        return _embedder_instance

    from app.core.config import settings
    from app.core.logging_config import get_logger

    logger = get_logger(__name__)

    if settings.EMBEDDING_PROVIDER == "fastembed":
        try:
            _embedder_instance = FastEmbedEmbedder()
            logger.info("memory.embedder_selected", provider="fastembed")
            return _embedder_instance
        except Exception as exc:  # noqa: BLE001
            logger.error("memory.fastembed_init_failed", error=str(exc))
            logger.info("memory.embedder_selected", provider="hashing", reason="fastembed init failed")
            _embedder_instance = HashingEmbedder()
            return _embedder_instance

    logger.info("memory.embedder_selected", provider="hashing", reason="EMBEDDING_PROVIDER=hashing")
    _embedder_instance = HashingEmbedder()
    return _embedder_instance
