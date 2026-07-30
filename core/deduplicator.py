"""
Deduplicador de vagas.
Usa hash SHA-256 (título + empresa + URL) para detectar duplicatas
tanto em memória (dentro da mesma execução) quanto no banco de dados.
"""

from collectors.base import RawJob
from repository.job_repository import JobRepository
from utils.logger import logger
from utils.text_utils import generate_job_hash


class Deduplicator:
    """
    Filtra vagas duplicadas em dois níveis:
        1. Em memória: evita duplicatas na mesma rodada de coleta.
        2. No banco: evita reprocessar vagas já armazenadas.
    """

    def __init__(self, job_repo: JobRepository):
        self._repo = job_repo
        self._seen_hashes: set[str] = set()   # cache da execução atual

    def filter(self, jobs: list[RawJob]) -> tuple[list[RawJob], int]:
        """
        Filtra uma lista de RawJob, removendo duplicatas.

        Returns:
            (vagas_novas, quantidade_duplicatas)
        """
        new_jobs: list[RawJob] = []
        duplicates = 0

        for job in jobs:
            h = generate_job_hash(job.title, job.company, job.url)

            # Duplicata em memória (mesma execução)
            if h in self._seen_hashes:
                duplicates += 1
                continue

            # Duplicata no banco (execuções anteriores)
            if self._repo.exists_by_hash(h):
                logger.debug(f"[Dedup] Duplicata no banco: '{job.title}' @ {job.company}")
                duplicates += 1
                self._seen_hashes.add(h)
                continue

            # Nova vaga
            self._seen_hashes.add(h)
            # Injeta o hash na vaga para persistência posterior
            job.extra["_hash"] = h
            new_jobs.append(job)

        logger.info(f"[Dedup] {len(new_jobs)} novas | {duplicates} duplicatas filtradas")
        return new_jobs, duplicates
