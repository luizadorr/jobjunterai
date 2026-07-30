"""
Provedor Groq — usa a API da Groq (llama3, mixtral etc.) para inferência.
A API da Groq é compatível com o formato OpenAI, tornando migração simples.
"""

from groq import AsyncGroq
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config.settings import get_settings
from utils.logger import logger
from .base import BaseProvider, LLMResponse


class GroqProvider(BaseProvider):
    """
    Provedor de LLM usando a API da Groq.

    Usa retry com backoff exponencial para lidar com rate limits.
    """

    name = "groq"

    def __init__(self):
        settings = get_settings()
        self._client = AsyncGroq(api_key=settings.groq_api_key)
        self._model = settings.groq_model

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True,
    )
    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> LLMResponse:
        messages = []

        if system:
            messages.append({"role": "system", "content": system})

        messages.append({"role": "user", "content": prompt})

        logger.debug(f"[Groq] Enviando prompt ({len(prompt)} chars) para {self._model}")

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )

            content = response.choices[0].message.content or ""
            usage = response.usage

            logger.debug(
                f"[Groq] Resposta recebida | "
                f"in={usage.prompt_tokens} out={usage.completion_tokens} tokens"
            )

            return LLMResponse(
                content=content,
                model=self._model,
                input_tokens=usage.prompt_tokens,
                output_tokens=usage.completion_tokens,
            )

        except Exception as e:
            logger.error(f"[Groq] Erro na API: {e}")
            raise
