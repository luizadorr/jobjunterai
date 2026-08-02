"""
Pipeline de processamento de vagas.

Sequência de uma execução:
    1. Coleta vagas via coletor
    2. Deduplica (memória + arquivo JSON)
    3. Persiste hashes das vagas novas no arquivo JSON
    4. Pré-filtra com base em keywords do perfil (sem LLM)
    5. Analisa com IA (score + reasoning)
    6. Notifica vagas com score acima do mínimo
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime

from ai.analyzer import JobAnalyzer
from ai.facade import LLMFacade
from collectors.base import BaseCollector, RawJob
from config.settings import get_settings
from core.deduplicator import Deduplicator
from core.seen_hashes import SeenHashes
from notifiers.base import BaseNotifier
from utils.logger import logger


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


class Pipeline:
    """
    Orquestra o fluxo completo de coleta, análise e notificação de vagas.
    Não usa banco de dados — deduplicação via arquivo JSON.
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
            return stats

        # ── 2. Deduplicação ────────────────────────────────────────────────────
        seen = SeenHashes()
        deduplicator = Deduplicator(seen)
        new_raw, stats.jobs_duplicated = deduplicator.filter(raw_jobs)
        stats.jobs_new = len(new_raw)

        if not new_raw:
            logger.info("[Pipeline] Nenhuma vaga nova. Encerrando.")
            return stats

        # ── 3. Persiste hashes ─────────────────────────────────────────────────
        # Salva imediatamente para que próximas execuções não reprocessem as mesmas vagas
        deduplicator.persist(new_raw)
        logger.info(f"[Pipeline] {stats.jobs_new} hashes salvos em seen_hashes.json")

        # ── 4. Pré-filtro ──────────────────────────────────────────────────────
        pre_filtered, discarded = self._pre_filter(new_raw)
        if discarded:
            logger.info(f"[Pipeline] Pré-filtro descartou {discarded} vagas irrelevantes")

        if not pre_filtered:
            logger.info("[Pipeline] Nenhuma vaga após pré-filtro. Encerrando.")
            return stats

        # ── 5. Análise IA ──────────────────────────────────────────────────────
        analyzer = JobAnalyzer(llm=self.llm, profile=self.profile)
        analyzed: list[RawJob] = []

        for job in pre_filtered:
            try:
                result = await analyzer.analyze(job)
                job.ai_score = result.score
                job.ai_reasoning = result.summary
                analyzed.append(job)
                stats.jobs_analyzed += 1
            except Exception as e:
                msg = f"Falha na análise '{job.title}': {e}"
                logger.error(f"[Pipeline] {msg}")
                stats.errors.append(msg)

            await asyncio.sleep(0.5)

        # ── 6. Notificação ─────────────────────────────────────────────────────
        qualified = [j for j in analyzed if (j.ai_score or 0) >= self.minimum_score]
        logger.info(f"[Pipeline] Vagas qualificadas: {len(qualified)}/{len(analyzed)}")

        for job in qualified:
            notified = await self._notify(job)
            if notified:
                stats.jobs_notified += 1

        logger.info(
            f"[Pipeline] Concluído | "
            f"Coletadas={stats.jobs_collected} Novas={stats.jobs_new} "
            f"Analisadas={stats.jobs_analyzed} Notificadas={stats.jobs_notified} "
            f"Duração={stats.duration_seconds:.1f}s"
        )
        return stats

    async def _notify(self, job: RawJob) -> bool:
        success = False
        for notifier in self.notifiers:
            ok = await notifier.send(job)
            if ok:
                success = True
            else:
                logger.warning(f"[Pipeline] Falha ao notificar via {notifier.name} para '{job.title}'")
        return success

    def _pre_filter(self, jobs: list[RawJob]) -> tuple[list[RawJob], int]:
        """
        Descarta vagas obviamente irrelevantes com base no título e descrição,
        sem usar o LLM. Usa penalty_keywords e profile keywords do perfil.
        """
        penalty = [kw.lower() for kw in self.profile.get("penalty_keywords", [])]
        profile_keywords = [kw.lower() for kw in self.profile.get("keywords", [])]
        technologies = [t.lower() for t in self.profile.get("technologies", [])]
        relevant_terms = set(profile_keywords + technologies)

        kept: list[RawJob] = []
        discarded = 0

        for job in jobs:
            searchable = f"{job.title} {job.description or ''}".lower()

            if any(p in searchable for p in penalty):
                logger.debug(f"[PreFilter] Descartado por penalty: '{job.title}'")
                discarded += 1
                continue

            if relevant_terms and not any(t in searchable for t in relevant_terms):
                logger.debug(f"[PreFilter] Descartado por sem relevância: '{job.title}'")
                discarded += 1
                continue

            kept.append(job)

        return kept, discarded
