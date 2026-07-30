from .base import BaseProvider, LLMResponse
from .groq_provider import GroqProvider

# Registry: nome → classe do provedor
PROVIDER_REGISTRY: dict[str, type[BaseProvider]] = {
    "groq": GroqProvider,
}

__all__ = ["BaseProvider", "LLMResponse", "GroqProvider", "PROVIDER_REGISTRY"]
