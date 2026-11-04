"""
Read access to Organizational Memory. Entries are written automatically
by the Reflection Engine (see orchestration_service.py) — there's no
manual create endpoint; memory is something the organization accumulates
by doing missions, not something a user populates directly.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import CurrentUser, get_memory_service
from app.schemas.memory import MemoryEntryRead, MemoryEntryWithScore
from app.services.memory_service import MemoryService

router = APIRouter()

MemorySvc = Annotated[MemoryService, Depends(get_memory_service)]


@router.get("", response_model=list[MemoryEntryRead])
def list_memory(current_user: CurrentUser, memory_service: MemorySvc) -> list[MemoryEntryRead]:
    entries = memory_service.list_recent()
    return [MemoryEntryRead.model_validate(e) for e in entries]


@router.get("/search", response_model=list[MemoryEntryWithScore])
def search_memory(
    current_user: CurrentUser,
    memory_service: MemorySvc,
    q: Annotated[str, Query(min_length=1, max_length=500)],
) -> list[MemoryEntryWithScore]:
    return memory_service.search(q)
