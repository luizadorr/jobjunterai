from .base import BaseCollector, RawJob
from .gupy import GupyCollector
from .linkedin import LinkedInCollector

# Registry: nome → classe do coletor
COLLECTOR_REGISTRY: dict[str, type[BaseCollector]] = {
    "gupy": GupyCollector,
    "linkedin": LinkedInCollector,
}


def get_collector(name: str) -> BaseCollector:
    """Retorna instância do coletor pelo nome."""
    cls = COLLECTOR_REGISTRY.get(name.lower())
    if cls is None:
        raise ValueError(f"Coletor '{name}' não encontrado. Disponíveis: {list(COLLECTOR_REGISTRY)}")
    return cls()


__all__ = ["BaseCollector", "RawJob", "GupyCollector", "LinkedInCollector", "get_collector", "COLLECTOR_REGISTRY"]
