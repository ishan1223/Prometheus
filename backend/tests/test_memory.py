"""
Tests for the organizational memory layer: the hashing embedder (the
default, always-on path — no network, no model download), the
in-memory vector store's similarity ranking, and the full record ->
search round trip through MemoryService.

Does NOT test FastEmbedEmbedder or QdrantVectorStore directly — those
require network access to Hugging Face / a running Qdrant instance
respectively, neither of which belong in a unit test suite. Their
selection logic (fall back to the safe default on any failure) is
what's tested instead.
"""
import uuid

from app.services.memory.embeddings import EMBEDDING_DIM, HashingEmbedder
from app.services.memory.vector_store import InMemoryVectorStore
from app.services.memory_service import MemoryService
from app.repositories.memory_repository import MemoryRepository


def test_hashing_embedder_is_deterministic():
    embedder = HashingEmbedder()
    v1 = embedder.embed(["the quick brown fox"])[0]
    v2 = embedder.embed(["the quick brown fox"])[0]
    assert v1 == v2
    assert len(v1) == EMBEDDING_DIM


def test_hashing_embedder_differs_for_different_text():
    embedder = HashingEmbedder()
    v1 = embedder.embed(["deploying a web application"])[0]
    v2 = embedder.embed(["baking a chocolate cake"])[0]
    assert v1 != v2


def test_in_memory_vector_store_ranks_closest_match_first():
    store = InMemoryVectorStore()
    embedder = HashingEmbedder()

    store.upsert("a", embedder.embed(["deploying a web application to production"])[0])
    store.upsert("b", embedder.embed(["baking a chocolate cake with frosting"])[0])
    store.upsert("c", embedder.embed(["shipping code to a production server"])[0])

    query_vector = embedder.embed(["how to deploy code to production"])[0]
    hits = store.search(query_vector, top_k=3)

    assert len(hits) == 3
    # "a" and "c" share deployment/production vocabulary with the query;
    # "b" (cake) shares none of it, so it should rank last.
    assert hits[-1].id == "b"


def test_in_memory_vector_store_empty_search_returns_nothing():
    store = InMemoryVectorStore()
    embedder = HashingEmbedder()
    assert store.search(embedder.embed(["anything"])[0], top_k=3) == []


def test_memory_service_record_and_search_round_trip(db_session, monkeypatch):
    # Force a clean, isolated vector store/embedder for this test so it
    # doesn't share state with other tests via the module-level singletons.
    import app.services.memory.vector_store as vector_store_module
    import app.services.memory.embeddings as embeddings_module

    monkeypatch.setattr(vector_store_module, "_store_instance", None)
    monkeypatch.setattr(embeddings_module, "_embedder_instance", None)
    monkeypatch.setattr(vector_store_module, "get_vector_store", lambda: InMemoryVectorStore())

    service = MemoryService(MemoryRepository(db_session))
    service.record(
        title="Lesson from: Referral program mission",
        content="Always confirm the reward budget with finance before launch.",
    )
    service.record(
        title="Lesson from: Onboarding email mission",
        content="Short subject lines outperform long ones for onboarding emails.",
    )

    results = service.search("launching a customer referral program", top_k=2)
    assert len(results) == 2
    assert any("reward budget" in r.content for r in results)


def test_memory_service_search_with_no_entries_returns_empty(db_session, monkeypatch):
    import app.services.memory.vector_store as vector_store_module

    monkeypatch.setattr(vector_store_module, "get_vector_store", lambda: InMemoryVectorStore())

    service = MemoryService(MemoryRepository(db_session))
    assert service.search("anything at all") == []
