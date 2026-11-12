"""
Tool interface for agent task execution.

Currently limited to read-only fetching and writing artifacts to Postgres.
Shell execution and external write integrations are not implemented yet.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ToolResult:
    success: bool
    output: str
    error: str | None = None


class Tool(ABC):
    name: str
    description: str  # shown to the LLM when deciding whether to use this tool

    @abstractmethod
    async def run(self, **kwargs: Any) -> ToolResult:
        raise NotImplementedError
