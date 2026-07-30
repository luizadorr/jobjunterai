"""
Interface base para provedores de LLM.
Implementar esta classe para adicionar um novo provedor (OpenAI, Ollama, etc.).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Resposta padronizada de qualquer provedor LLM."""
    content: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class BaseProvider(ABC):
    """
    Contrato que todo provedor de LLM deve implementar.

    Para adicionar um novo provedor:
        1. Crie um arquivo em ai/providers/<nome>.py
        2. Herde de BaseProvider e implemente complete()
        3. Registre no ai/providers/__init__.py
    """

    name: str = "base"

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> LLMResponse:
        """
        Envia um prompt ao LLM e retorna a resposta.

        Args:
            prompt: Conteúdo da mensagem do usuário
            system: Instrução de sistema (opcional)
            max_tokens: Limite de tokens na resposta
            temperature: Criatividade da resposta (0.0 = determinístico)

        Returns:
            LLMResponse com content e metadados
        """
        ...
