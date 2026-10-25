"""
Picks the active LLM provider once per process based on config, so every
call site (`get_llm_provider()`) gets a cached singleton instead of
re-reading settings and re-instantiating a client per request.
"""
from functools import lru_cache

from app.core.config import settings
from app.core.logging_config import get_logger
from app.services.llm.anthropic_provider import AnthropicProvider
from app.services.llm.base import LLMProvider
from app.services.llm.gemini_provider import GeminiProvider
from app.services.llm.simulated_provider import SimulatedProvider

logger = get_logger(__name__)


class LLMConfigError(Exception):
    pass


@lru_cache
def get_llm_provider() -> LLMProvider:
    provider = settings.LLM_PROVIDER.lower()

    if provider == "simulated":
        logger.info("llm.provider_selected", provider="simulated", reason="LLM_PROVIDER=simulated")
        return SimulatedProvider()

    if provider == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise LLMConfigError("LLM_PROVIDER=anthropic requires ANTHROPIC_API_KEY to be set.")
        logger.info("llm.provider_selected", provider="anthropic", reason="LLM_PROVIDER=anthropic")
        return AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL)

    if provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise LLMConfigError("LLM_PROVIDER=gemini requires GEMINI_API_KEY to be set.")
        logger.info("llm.provider_selected", provider="gemini", reason="LLM_PROVIDER=gemini")
        return GeminiProvider(settings.GEMINI_API_KEY, settings.GEMINI_MODEL)

    # provider == "auto": prefer Gemini, then Anthropic, then simulate.
    if settings.GEMINI_API_KEY:
        logger.info("llm.provider_selected", provider="gemini", reason="auto: GEMINI_API_KEY present")
        return GeminiProvider(settings.GEMINI_API_KEY, settings.GEMINI_MODEL)

    if settings.ANTHROPIC_API_KEY:
        logger.info("llm.provider_selected", provider="anthropic", reason="auto: ANTHROPIC_API_KEY present")
        return AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL)

    logger.info("llm.provider_selected", provider="simulated", reason="auto: no API key set")
    return SimulatedProvider()
