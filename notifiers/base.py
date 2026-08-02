"""
Interface base para notificadores.
Adicionar um novo canal (Discord, email etc.) basta herdar desta classe.
"""

from abc import ABC, abstractmethod
from collectors.base import RawJob


class BaseNotifier(ABC):
    """Contrato para todos os notificadores do sistema."""

    name: str = "base"

    @abstractmethod
    async def send(self, job: RawJob) -> bool:
        """
        Envia notificação sobre uma vaga.

        Args:
            job: Vaga a ser notificada (com score e reasoning já preenchidos)

        Returns:
            True se enviado com sucesso, False caso contrário
        """
        ...

    @abstractmethod
    async def send_error(self, message: str) -> bool:
        """Envia alerta de erro de sistema."""
        ...
