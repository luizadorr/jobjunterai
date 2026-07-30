"""
Model Notification — registra cada notificação enviada ao usuário.
"""

from sqlalchemy import String, Integer, Boolean, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base, TimestampMixin


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )

    channel: Mapped[str] = mapped_column(String(50), nullable=False)   # telegram
    status: Mapped[str] = mapped_column(String(20), nullable=False)    # sent | failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    message_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    job = relationship("Job", backref="notifications", lazy="select")

    def __repr__(self) -> str:
        return f"<Notification id={self.id} job_id={self.job_id} channel={self.channel} status={self.status}>"
