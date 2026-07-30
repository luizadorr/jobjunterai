"""
Repositório de vagas — abstrai o acesso à tabela jobs.
"""

from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from models.job import Job


class JobRepository:
    def __init__(self, session: Session):
        self.session = session

    def exists_by_hash(self, hash: str) -> bool:
        """Verifica se já existe uma vaga com esse hash (anti-duplicata)."""
        stmt = select(Job.id).where(Job.hash == hash).limit(1)
        result = self.session.execute(stmt).scalar_one_or_none()
        return result is not None

    def save(self, job: Job) -> Job:
        """Persiste uma nova vaga no banco."""
        self.session.add(job)
        self.session.flush()
        return job

    def get_by_id(self, job_id: int) -> Job | None:
        return self.session.get(Job, job_id)

    def get_by_hash(self, hash: str) -> Job | None:
        stmt = select(Job).where(Job.hash == hash)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_pending_analysis(self, limit: int = 50) -> list[Job]:
        """Retorna vagas que ainda não foram analisadas pela IA."""
        stmt = (
            select(Job)
            .where(and_(Job.ai_analyzed == False, Job.discarded == False))
            .order_by(Job.created_at.asc())
            .limit(limit)
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_pending_notification(self, minimum_score: float, limit: int = 50) -> list[Job]:
        """Retorna vagas analisadas com score suficiente e ainda não notificadas."""
        stmt = (
            select(Job)
            .where(
                and_(
                    Job.ai_analyzed == True,
                    Job.notified == False,
                    Job.discarded == False,
                    Job.ai_score >= minimum_score,
                )
            )
            .order_by(Job.ai_score.desc())
            .limit(limit)
        )
        return list(self.session.execute(stmt).scalars().all())

    def mark_notified(self, job_id: int) -> None:
        job = self.session.get(Job, job_id)
        if job:
            job.notified = True
            self.session.flush()

    def update_ai_analysis(
        self, job_id: int, score: float, reasoning: str
    ) -> None:
        job = self.session.get(Job, job_id)
        if job:
            job.ai_score = score
            job.ai_reasoning = reasoning
            job.ai_analyzed = True
            self.session.flush()

    def get_recent(self, limit: int = 10) -> list[Job]:
        stmt = select(Job).order_by(Job.created_at.desc()).limit(limit)
        return list(self.session.execute(stmt).scalars().all())
