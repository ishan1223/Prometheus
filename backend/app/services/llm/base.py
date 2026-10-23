"""Provider-agnostic LLM interface for mission stages."""
from abc import ABC, abstractmethod


class LLMError(Exception):
    """Raised when a provider fails to produce a usable response."""


class LLMProvider(ABC):
    @abstractmethod
    async def complete(
        self, system: str, prompt: str, max_tokens: int, stage: str | None = None
    ) -> str:
        """Return raw text completion for a single-turn prompt.

        `stage` is optional metadata (e.g. "mission_plan", "task_execution")
        used for logging and by the simulated provider to pick a realistic
        canned shape. Real providers may ignore it.
        """
        raise NotImplementedError

    async def complete_json(
        self, system: str, prompt: str, max_tokens: int, stage: str | None = None
    ) -> dict:
        """
        Complete and parse the result as JSON. Providers may override this
        for native structured-output support; the default just enforces
        the instruction and parses defensively.
        """
        import json

        json_system = (
            f"{system}\n\n"
            "Respond with ONLY a single valid JSON object. No prose, no markdown "
            "code fences, no explanation before or after — the entire response "
            "body must be parseable by json.loads()."
        )
        raw = await self.complete(json_system, prompt, max_tokens, stage=stage)
        cleaned = _strip_code_fences(raw)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise LLMError(f"Provider returned non-JSON output: {raw[:200]!r}") from exc


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text
