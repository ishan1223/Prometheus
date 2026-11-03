"""
Ties the repository (durable metadata in Postgres) to the vector store
(similarity search) and embedder (text -> vector). This is the only
place either of those is touched directly — orchestration and the API
endpoints go through this service, never the vector store or embedder
themselves.
"""
from app.core.config import settings
from app.models.memory_entry import MemoryEntry, MemoryKind
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import MemoryEntryRead, MemoryEntryWithScore
from app.services.memory.embeddings import get_embedder
from app.services.memory.vector_store import get_vector_store


class MemoryService:
    def __init__(self, memory_repository: MemoryRepository):
        self.memory_repository = memory_repository

    def record(
        self, title: str, content: str, kind: MemoryKind = MemoryKind.LESSON, source_mission_id=None
    ) -> MemoryEntry:
        entry = MemoryEntry(
            title=title, content=content, kind=kind, source_mission_id=source_mission_id
        )
        entry = self.memory_repository.create(entry)

        embedder = get_embedder()
        vector = embedder.embed([f"{title}\n{content}"])[0]
        get_vector_store().upsert(str(entry.id), vector)

        return entry

    def search(self, query: str, top_k: int | None = None) -> list[MemoryEntryWithScore]:
        top_k = top_k or settings.MEMORY_TOP_K
        embedder = get_embedder()
        query_vector = embedder.embed([query])[0]

        hits = get_vector_store().search(query_vector, top_k)
        if not hits:
            return []

        import uuid as uuid_module

        hit_ids = [uuid_module.UUID(h.id) for h in hits]
        entries_by_id = {e.id: e for e in self.memory_repository.get_many(hit_ids)}

        results = []
        for hit in hits:
            entry = entries_by_id.get(uuid_module.UUID(hit.id))
            if entry is not None:
                base = MemoryEntryRead.model_validate(entry).model_dump()
                results.append(MemoryEntryWithScore(**base, relevance=hit.score))
        return results

    def list_recent(self, limit: int = 50) -> list[MemoryEntry]:
        return self.memory_repository.list_recent(limit)
