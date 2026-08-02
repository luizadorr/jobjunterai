"""
Testes para o Deduplicador.
"""

from unittest.mock import MagicMock

from collectors.base import RawJob
from core.deduplicator import Deduplicator
from utils.text_utils import generate_job_hash


def make_raw_job(title="Dev Full Stack", company="Empresa X", url="https://exemplo.com/vaga/1") -> RawJob:
    return RawJob(title=title, company=company, url=url, source="gupy")


def make_seen(contains=False) -> MagicMock:
    seen = MagicMock()
    seen.contains.return_value = contains
    return seen


class TestDeduplicator:
    def test_nova_vaga_passa(self):
        dedup = Deduplicator(make_seen(contains=False))
        novas, duplicatas = dedup.filter([make_raw_job()])
        assert len(novas) == 1
        assert duplicatas == 0

    def test_duplicata_na_mesma_lista(self):
        dedup = Deduplicator(make_seen(contains=False))
        novas, duplicatas = dedup.filter([make_raw_job(), make_raw_job()])
        assert len(novas) == 1
        assert duplicatas == 1

    def test_duplicata_no_arquivo(self):
        dedup = Deduplicator(make_seen(contains=True))
        novas, duplicatas = dedup.filter([make_raw_job()])
        assert len(novas) == 0
        assert duplicatas == 1

    def test_hash_injetado_no_extra(self):
        dedup = Deduplicator(make_seen(contains=False))
        job = make_raw_job()
        novas, _ = dedup.filter([job])
        assert "_hash" in novas[0].extra
        assert novas[0].extra["_hash"] == generate_job_hash(job.title, job.company, job.url)

    def test_vagas_diferentes_passam(self):
        dedup = Deduplicator(make_seen(contains=False))
        job1 = make_raw_job(url="https://exemplo.com/vaga/1")
        job2 = make_raw_job(url="https://exemplo.com/vaga/2")
        novas, duplicatas = dedup.filter([job1, job2])
        assert len(novas) == 2
        assert duplicatas == 0

    def test_persist_chama_save(self):
        seen = make_seen(contains=False)
        dedup = Deduplicator(seen)
        job = make_raw_job()
        job.extra["_hash"] = "abc123"
        dedup.persist([job])
        seen.add.assert_called_once_with("abc123")
        seen.save.assert_called_once()
