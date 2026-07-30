from .base import BaseNotifier
from .telegram import TelegramNotifier

NOTIFIER_REGISTRY: dict[str, type[BaseNotifier]] = {
    "telegram": TelegramNotifier,
}


def get_notifier(name: str) -> BaseNotifier:
    cls = NOTIFIER_REGISTRY.get(name.lower())
    if cls is None:
        raise ValueError(f"Notificador '{name}' não encontrado. Disponíveis: {list(NOTIFIER_REGISTRY)}")
    return cls()


__all__ = ["BaseNotifier", "TelegramNotifier", "get_notifier", "NOTIFIER_REGISTRY"]
