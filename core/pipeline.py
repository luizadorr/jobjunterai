"""
Pipeline de processamento de vagas.

Sequência de uma execução:
    1. Coleta vagas via coletores habilitados
    2. Deduplica (memória + banco)
    3. Persiste vagas novas no banco
    4. Analisa com IA (score + reasoning)
    5. Notifica vagas com score acima do mínimo
    6. Registra resultado no RunLog
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime

from ai.analyzer import JobAnalyzer
from ai.facade import LLMFacade
from collectors.base import BaseCollector, RawJob
from config.settings import get_settings
from models.job import Job
from models.notification import Notification
from models.run_log import RunLog
from notifiers.base import BaseNotifier
from repository.database import get_session
from repository.job_repository import JobRepository
from repository.notification_repository import NotificationRepository, RunLogRepository
from utils.logger import logger
from utils.text_utils import generate_job_hash
from .deduplicator import Deduplicator


@dataclass
class PipelineStats:
    """Estatísticas de uma execução do pipeline."""
    profile_name: str = ""
    collector_name: str = ""
    jobs_collected: int = 0
    jobs_new: int = 0
    jobs_duplicated: int = 0
    jobs_analyzed: int = 0
    jobs_notified: int = 0
    errors: list[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)

    @property
    def duration_seconds(self) -> float:
        return (datetime.now() - self.started_at).total_seconds()

    @property
    def status(self) -> str:
        if self.errors and self.jobs_new == 0:
            return "failed"
        elif self.errors:
            return "partial"
        return "success"


class Pipeline:
    """
    Orquestra o fluxo completo de coleta, análise e notificação de vagas.
    """

    def __init__(
        self,
        collector: BaseCollector,
        notifiers: list[BaseNotifier],
        llm: LLMFacade,
        profile: dict,
    ):
        self.collector = collector
        self.notifiers = notifiers
        self.llm = llm
        self.profile = profile
        self.minimum_score = profile.get("minimum_score", get_settings().ai_minimum_score)

    async def run(self) -> PipelineStats:
        """Executa o pipeline completo para um coletor e perfil."""
        stats = PipelineStats(
            profile_name=self.profile.get("name", ""),
            collector_name=self.collector.name,
        )

        logger.info(
            f"[Pipeline] Iniciando | Perfil: '{stats.profile_name}' | Coletor: {stats.collector_name}"
        )

        # ── 1. Coleta ──────────────────────────────────────────────────────────
        try:
            locations = self.profile.get("locations") or [self.profile.get("location", "")]
            raw_jobs = await self.collector.collect(
                keywords=self.profile.get("keywords", []),
                locations=locations,
            )
            stats.jobs_collected = len(raw_jobs)
            logger.info(f"[Pipeline] Coletadas: {stats.jobs_collected} vagas brutas")
        except Exception as e:
            msg = f"Falha na coleta ({self.collector.name}): {e}"
            logger.error(f"[Pipeline] {msg}")
            stats.errors.append(msg)
            await self._save_run_log(stats)
            return stats

        # ── 2. Deduplicação + 3. Persistência ─────────────────────────────────
        new_jobs_db: list[Job] = []
        with get_session() as session:
            job_repo = JobRepository(session)
            deduplicator = Deduplicator(job_repo)

            new_raw, stats.jobs_duplicated = deduplicator.filter(raw_jobs)
            stats.jobs_new = len(new_raw)

            for raw in new_raw:
                job = self._raw_to_model(raw)
                job_repo.save(job)
                new_jobs_db.append(job)

        logger.info(f"[Pipeline] Novas vagas persistidas: {stats.jobs_new}")

        if not new_jobs_db:
            logger.info("[Pipeline] Nenhuma vaga nova. Encerrando.")
            await self._save_run_log(stats)
            return stats

        # ── 4. Análise IA ──────────────────────────────────────────────────────
        analyzer = JobAnalyzer(llm=self.llm, profile=self.profile)
        analyzed_jobs: list[Job] = []
        pending_ai_updates: list[tuple[int, float, str]] = []  # (id, score, reasoning)

        for job in new_jobs_db:
            try:
                result = await analyzer.analyze(job)
                job.ai_score = result.score
                job.ai_reasoning = result.summary
                job.ai_analyzed = True
                analyzed_jobs.append(job)
                pending_ai_updates.append((job.id, result.score, result.summary))
                stats.jobs_analyzed += 1
            except Exception as e:
                msg = f"Falha na análise '{job.title}': {e}"
                logger.error(f"[Pipeline] {msg}")
                stats.errors.append(msg)

            # Pequena pausa entre análises para não estourar rate limit
            await asyncio.sleep(0.5)

        if pending_ai_updates:
            with get_session() as session:
                repo = JobRepository(session)
                for job_id, score, reasoning in pending_ai_updates:
                    repo.update_ai_analysis(job_id=job_id, score=score, reasoning=reasoning)

        # ── 5. Notificação ─────────────────────────────────────────────────────
        qualified = [j for j in analyzed_jobs if (j.ai_score or 0) >= self.minimum_score]
        logger.info(f"[Pipeline] Vagas qualificadas para notificação: {len(qualified)}/{len(analyzed_jobs)}")

        notification_records: list[Notification] = []
        notified_job_ids: list[int] = []

        for job in qualified:
            notified, records = await self._notify(job)
            notification_records.extend(records)
            if notified:
                stats.jobs_notified += 1
                notified_job_ids.append(job.id)

        if notification_records or notified_job_ids:
            with get_session() as session:
                notif_repo = NotificationRepository(session)
                job_repo = JobRepository(session)
                for record in notification_records:
                    notif_repo.save(record)
                for job_id in notified_job_ids:
                    job_repo.mark_notified(job_id)

        # ── 6. RunLog ──────────────────────────────────────────────────────────
        await self._save_run_log(stats)

        logger.info(
            f"[Pipeline] Concluído | "
            f"Coletadas={stats.jobs_collected} Novas={stats.jobs_new} "
            f"Analisadas={stats.jobs_analyzed} Notificadas={stats.jobs_notified} "
            f"Duração={stats.duration_seconds:.1f}s"
        )
        return stats

    async def _notify(self, job: Job) -> tuple[bool, list[Notification]]:
        """Envia notificação e retorna (sucesso, registros para salvar em batch)."""
        success = False
        records: list[Notification] = []
        for notifier in self.notifiers:
            ok = await notifier.send(job)
            records.append(Notification(
                job_id=job.id,
                channel=notifier.name,
                status="sent" if ok else "failed",
            ))
            if ok:
                success = True
            else:
                logger.warning(
                    f"[Pipeline] Falha ao notificar via {notifier.name} para '{job.title}'"
                )
        return success, records

    def _raw_to_model(self, raw: RawJob) -> Job:
        """Converte RawJob em model Job para persistência."""
        return Job(
            hash=raw.extra.get("_hash", generate_job_hash(raw.title, raw.company, raw.url)),
            title=raw.title,
            company=raw.company,
            url=raw.url,
            source=raw.source,
            location=raw.location,
            modality=raw.modality,
            salary=raw.salary,
            description=raw.description,
            external_id=raw.external_id,
            posted_at=raw.posted_at,
            search_profile=self.profile.get("name"),
        )

    async def _save_run_log(self, stats: PipelineStats) -> None:
        """Persiste o resultado da execução no banco."""
        try:
            with get_session() as session:
                run_log = RunLog(
                    status=stats.status,
                    profile_name=stats.profile_name,
                    collector=stats.collector_name,
                    jobs_collected=stats.jobs_collected,
                    jobs_new=stats.jobs_new,
                    jobs_duplicated=stats.jobs_duplicated,
                    jobs_analyzed=stats.jobs_analyzed,
                    jobs_notified=stats.jobs_notified,
                    duration_seconds=stats.duration_seconds,
                    error_message="; ".join(stats.errors)[:1000] if stats.errors else None,
                )
                RunLogRepository(session).save(run_log)
        except Exception as e:
            logger.error(f"[Pipeline] Falha ao salvar RunLog: {e}")
