"""
Orchestrator — coordena todos os perfis de busca e coletores.

Fluxo:
    1. Carrega perfis do search_profiles.yaml
    2. Para cada perfil habilitado:
        a. Para cada coletor do perfil:
            - Instancia Pipeline com o coletor, notificadores e LLM
            - Executa o pipeline
    3. Agrega estatísticas e envia resumo
"""

import asyncio
from pathlib import Path

import yaml

from ai.facade import LLMFacade
from collectors import get_collector
from notifiers import get_notifier
from notifiers.telegram import TelegramNotifier
from repository.database import init_db
from utils.logger import logger
from .pipeline import Pipeline, PipelineStats


PROFILES_PATH = Path(__file__).parent.parent / "config" / "search_profiles.yaml"


class Orchestrator:
    """
    Ponto de entrada principal do agente.
    Chamado pelo run.py a cada execução do cron.
    """

    def __init__(self, provider_name: str = "groq"):
        self.llm = LLMFacade(provider_name=provider_name)

    async def run(self) -> None:
        """Executa o ciclo completo de monitoramento."""
        logger.info("=" * 60)
        logger.info("Job Hunter AI — Iniciando ciclo de monitoramento")
        logger.info("=" * 60)

        # Garante que o banco e tabelas existem
        init_db()

        profiles = self._load_profiles()
        if not profiles:
            logger.warning("Nenhum perfil de busca habilitado encontrado.")
            return

        notifiers = self._build_notifiers()

        tasks = []
        for profile in profiles:
            if not profile.get("enabled", True):
                logger.info(f"Perfil '{profile.get('name')}' desabilitado. Pulando.")
                continue
            for collector_name in profile.get("collectors", []):
                tasks.append(self._run_single_pipeline(profile, collector_name, notifiers))

        if not tasks:
            logger.warning("Nenhuma combinação de perfil/coletor habilitada.")
            return

        results = await asyncio.gather(*tasks, return_exceptions=True)
        all_stats: list[PipelineStats] = []
        for r in results:
            if isinstance(r, Exception):
                logger.error(f"[Orchestrator] Pipeline falhou inesperadamente: {r}")
            elif r is not None:
                all_stats.append(r)

        # Envia resumo consolidado
        await self._send_summary(notifiers, all_stats)
        logger.info("Job Hunter AI — Ciclo concluído.")

    async def _run_single_pipeline(
        self, profile: dict, collector_name: str, notifiers: list
    ) -> PipelineStats | None:
        """Executa o pipeline para um par (perfil, coletor)."""
        logger.info(
            f"Iniciando pipeline: '{profile.get('name')}' | Coletor: {collector_name}"
        )
        try:
            collector = get_collector(collector_name)
            pipeline = Pipeline(
                collector=collector,
                notifiers=notifiers,
                llm=self.llm,
                profile=profile,
            )
            return await pipeline.run()
        except Exception as e:
            logger.error(
                f"Erro crítico no pipeline [{profile.get('name')} / {collector_name}]: {e}"
            )
            return None

    def _load_profiles(self) -> list[dict]:
        """Carrega e valida perfis de busca do YAML."""
        if not PROFILES_PATH.exists():
            logger.error(f"Arquivo de perfis não encontrado: {PROFILES_PATH}")
            return []

        with open(PROFILES_PATH, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        profiles = data.get("profiles", [])
        logger.info(f"[Orchestrator] {len(profiles)} perfil(is) carregado(s)")
        return profiles

    def _build_notifiers(self) -> list:
        """Instancia os notificadores configurados."""
        # Por ora, sempre usa Telegram. Futuramente pode ler do YAML.
        try:
            return [get_notifier("telegram")]
        except Exception as e:
            logger.error(f"[Orchestrator] Falha ao instanciar notificadores: {e}")
            return []

    async def _send_summary(self, notifiers, all_stats: list[PipelineStats]) -> None:
        """Envia resumo agregado de todas as execuções."""
        if not all_stats or not notifiers:
            return

        total_stats = {
            "collected": sum(s.jobs_collected for s in all_stats),
            "new": sum(s.jobs_new for s in all_stats),
            "analyzed": sum(s.jobs_analyzed for s in all_stats),
            "notified": sum(s.jobs_notified for s in all_stats),
            "duration": f"{sum(s.duration_seconds for s in all_stats):.1f}s",
        }

        # Só envia resumo se encontrou algo
        if total_stats["collected"] == 0:
            logger.info("[Orchestrator] Nenhuma vaga coletada. Resumo não enviado.")
            return

        for notifier in notifiers:
            if isinstance(notifier, TelegramNotifier):
                await notifier.send_summary(total_stats)
