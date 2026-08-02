"""
Deduplicador de vagas.
Usa hash SHA-256 (título + empresa + URL) para detectar duplicatas
em memória (mesma execução) e em arquivo JSON (execuções anteriores).
"""

from collectors.base import RawJob
from core.seen_hashes import SeenHashes
from utils.logger import logger
from utils.text_utils import generate_job_hash


class Deduplicator:
    """
    Filtra vagas duplicadas em dois níveis:
        1. Em memória: evita duplicatas na mesma rodada de coleta.
        2. Arquivo JSON: evita reprocessar vagas de execuções anteriores.
    """

    def __init__(self, seen: SeenHashes):
        self._seen = seen
        self._in_memory: set[str] = set()

    def filter(self, jobs: list[RawJob]) -> tuple[list[RawJob], int]:
        """
        Filtra duplicatas e injeta o hash em job.extra["_hash"].

        Returns:
            (vagas_novas, quantidade_duplicatas)
        """
        new_jobs: list[RawJob] = []
        duplicates = 0

        for job in jobs:
            h = generate_job_hash(job.title, job.company, job.url)

            if h in self._in_memory or self._seen.contains(h):
                duplicates += 1
                self._in_memory.add(h)
                continue

            self._in_memory.add(h)
            job.extra["_hash"] = h
            new_jobs.append(job)

        logger.info(f"[Dedup] {len(new_jobs)} novas | {duplicates} duplicatas filtradas")
        return new_jobs, duplicates

    def persist(self, jobs: list[RawJob]) -> None:
        """Salva hashes de todas as vagas processadas no arquivo JSON."""
        for job in jobs:
            h = job.extra.get("_hash")
            if h:
                self._seen.add(h)
        self._seen.save()
