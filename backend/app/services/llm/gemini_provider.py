"""
Real Gemini-backed provider (google-genai SDK). Uses the async client
namespace (`client.aio.models`) for the same reason AnthropicProvider
does — orchestration awaits many of these, and a blocking call would
stall the event loop for every other in-flight mission.
"""
from google import genai
from google.genai import types

from app.core.logging_config import get_logger
from app.services.llm.base import LLMError, LLMProvider

logger = get_logger(__name__)


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self._client = genai.Client(api_key=api_key)
        self._model = model

    async def complete(self, system: str, prompt: str, max_tokens: int, stage: str | None = None) -> str:
        try:
            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    max_output_tokens=max_tokens,
                ),
            )
        except Exception as exc:  # google-genai raises several exception types; normalize them
            logger.error("gemini_provider.api_error", error=str(exc), stage=stage)
            raise LLMError(f"Gemini API error: {exc}") from exc

        text = getattr(response, "text", None)
        if not text:
            raise LLMError("Gemini response contained no text content.")
        return text
