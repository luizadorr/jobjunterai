"""
Model RunLog — registra o resultado de cada execução do agente.
Essencial para monitorar saúde do sistema quando rodando via cron.
"""

from sqlalchemy import String, Integer, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base, TimestampMixin


class RunLog(Base, TimestampMixin):
    __tablename__ = "run_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    status: Mapped[str] = mapped_column(String(20), nullable=False)    # success | partial | failed
    profile_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    collector: Mapped[str | None] = mapped_column(String(50), nullable=True)

    jobs_collected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_duplicated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_analyzed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    jobs_notified: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    duration_seconds: Mapped[float | None] = mapped_column(nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<RunLog id={self.id} status={self.status} "
            f"new={self.jobs_new} notified={self.jobs_notified}>"
        )
