"""
Classe abstrata BaseCollector.
Todo novo coletor deve herdar desta classe e implementar `collect()`.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RawJob:
    """
    Representa uma vaga bruta coletada, antes de ser persistida.
    Campos opcionais serão preenchidos quando disponíveis.
    """
    title: str
    company: str
    url: str
    source: str                        # gupy | linkedin

    location: str | None = None
    modality: str | None = None
    salary: str | None = None
    experience_level: str | None = None
    description: str | None = None
    external_id: str | None = None
    posted_at: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    # Preenchido pelo JobAnalyzer após análise
    ai_score: float | None = None
    ai_reasoning: str | None = None


class BaseCollector(ABC):
    """
    Interface base para coletores de vagas.

    Subclasses devem implementar:
        - collect(keywords, location, **kwargs) -> list[RawJob]

    Coletores são stateless: cada chamada é independente.
    """

    name: str = "base"

    @abstractmethod
    async def collect(
        self,
        keywords: list[str],
        locations: list[str],
        **kwargs,
    ) -> list[RawJob]:
        """
        Coleta vagas da plataforma e retorna uma lista de RawJob.

        Args:
            keywords: termos de busca
            locations: lista de localizações desejadas
            **kwargs: parâmetros adicionais específicos do coletor

        Returns:
            Lista de vagas brutas coletadas
        """
        ...

    def __repr__(self) -> str:
        return f"<Collector name={self.name}>"
