"""
Repositório de notificações e logs de execução.
"""

from sqlalchemy.orm import Session
from sqlalchemy import select

from models.notification import Notification
from models.run_log import RunLog


class NotificationRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, notification: Notification) -> Notification:
        self.session.add(notification)
        self.session.flush()
        return notification

    def get_by_job_id(self, job_id: int) -> list[Notification]:
        stmt = select(Notification).where(Notification.job_id == job_id)
        return list(self.session.execute(stmt).scalars().all())


class RunLogRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, run_log: RunLog) -> RunLog:
        self.session.add(run_log)
        self.session.flush()
        return run_log

    def get_recent(self, limit: int = 20) -> list[RunLog]:
        stmt = select(RunLog).order_by(RunLog.created_at.desc()).limit(limit)
        return list(self.session.execute(stmt).scalars().all())
