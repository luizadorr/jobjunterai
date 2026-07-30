"""
Testes para o Deduplicador.
"""

import pytest
from unittest.mock import MagicMock

from collectors.base import RawJob
from core.deduplicator import Deduplicator
from utils.text_utils import generate_job_hash


def make_raw_job(title="Dev Full Stack", company="Empresa X", url="https://exemplo.com/vaga/1") -> RawJob:
    return RawJob(title=title, company=company, url=url, source="gupy")


class TestDeduplicator:
    def setup_method(self):
        """Configura mock do repositório antes de cada teste."""
        self.repo_mock = MagicMock()
        self.repo_mock.exists_by_hash.return_value = False
        self.dedup = Deduplicator(self.repo_mock)

    def test_nova_vaga_passa(self):
        job = make_raw_job()
        novas, duplicatas = self.dedup.filter([job])
        assert len(novas) == 1
        assert duplicatas == 0

    def test_duplicata_na_mesma_lista(self):
        job1 = make_raw_job()
        job2 = make_raw_job()  # mesma vaga
        novas, duplicatas = self.dedup.filter([job1, job2])
        assert len(novas) == 1
        assert duplicatas == 1

    def test_duplicata_no_banco(self):
        self.repo_mock.exists_by_hash.return_value = True
        job = make_raw_job()
        novas, duplicatas = self.dedup.filter([job])
        assert len(novas) == 0
        assert duplicatas == 1

    def test_hash_injetado_no_extra(self):
        job = make_raw_job()
        novas, _ = self.dedup.filter([job])
        assert "_hash" in novas[0].extra
        expected_hash = generate_job_hash(job.title, job.company, job.url)
        assert novas[0].extra["_hash"] == expected_hash

    def test_vagas_diferentes_passam(self):
        job1 = make_raw_job(url="https://exemplo.com/vaga/1")
        job2 = make_raw_job(url="https://exemplo.com/vaga/2")
        novas, duplicatas = self.dedup.filter([job1, job2])
        assert len(novas) == 2
        assert duplicatas == 0
