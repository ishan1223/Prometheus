"""
Real Anthropic-backed provider. Uses the async client so orchestration
(which awaits many of these concurrently across departments) doesn't
block the event loop per call.
"""
import anthropic

from app.core.logging_config import get_logger
from app.services.llm.base import LLMError, LLMProvider

logger = get_logger(__name__)


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    async def complete(self, system: str, prompt: str, max_tokens: int, stage: str | None = None) -> str:
        try:
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": prompt}],
            )
        except anthropic.APIError as exc:
            logger.error("anthropic_provider.api_error", error=str(exc))
            raise LLMError(f"Anthropic API error: {exc}") from exc

        text_blocks = [block.text for block in response.content if block.type == "text"]
        if not text_blocks:
            raise LLMError("Anthropic response contained no text content.")
        return "".join(text_blocks)
