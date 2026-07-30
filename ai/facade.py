"""
LLMFacade — ponto único de acesso à IA no projeto.

Desacopla toda a lógica de negócio do provedor específico.
Para trocar de Groq para OpenAI, basta mudar a variável LLM_PROVIDER no .env.
"""

from utils.logger import logger
from .providers.base import BaseProvider, LLMResponse
from .providers import PROVIDER_REGISTRY


class LLMFacade:
    """
    Fachada para interação com LLMs.

    Instancia o provedor correto com base na configuração e
    expõe uma interface simples e estável para o resto do sistema.
    """

    def __init__(self, provider_name: str = "groq"):
        provider_cls = PROVIDER_REGISTRY.get(provider_name.lower())
        if provider_cls is None:
            raise ValueError(
                f"Provedor '{provider_name}' não encontrado. "
                f"Disponíveis: {list(PROVIDER_REGISTRY)}"
            )
        self._provider: BaseProvider = provider_cls()
        logger.info(f"[LLMFacade] Provedor ativo: {self._provider.name}")

    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> str:
        """
        Envia prompt ao LLM e retorna apenas o texto da resposta.
        Encapsula tratamento de erros.
        """
        try:
            response: LLMResponse = await self._provider.complete(
                prompt=prompt,
                system=system,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.content
        except Exception as e:
            logger.error(f"[LLMFacade] Falha na inferência: {e}")
            raise

    @property
    def provider_name(self) -> str:
        return self._provider.name
