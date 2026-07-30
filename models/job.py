"""
Model Job — representa uma vaga de emprego coletada.
"""

from sqlalchemy import String, Text, Integer, Float, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base, TimestampMixin


class Job(Base, TimestampMixin):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Identificação única da vaga
    hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    # Dados da vaga
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    modality: Mapped[str | None] = mapped_column(String(50), nullable=True)
    salary: Mapped[str | None] = mapped_column(String(100), nullable=True)
    experience_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    source: Mapped[str] = mapped_column(String(50), nullable=False)   # gupy | linkedin
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    posted_at: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Análise da IA
    ai_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_analyzed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Controle
    search_profile: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    discarded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index("ix_jobs_source_score", "source", "ai_score"),
        Index("ix_jobs_notified", "notified"),
    )

    def __repr__(self) -> str:
        return f"<Job id={self.id} title='{self.title}' company='{self.company}' score={self.ai_score}>"
