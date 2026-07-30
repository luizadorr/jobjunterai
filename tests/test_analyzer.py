"""
Testes para o JobAnalyzer.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from ai.analyzer import JobAnalyzer
from models.job import Job


PROFILE = {
    "name": "Test Profile",
    "technologies": ["PHP", "Laravel", "Vue.js"],
    "experience_levels": ["junior"],
    "boost_keywords": ["php", "laravel"],
    "penalty_keywords": ["senior", "10 anos"],
    "minimum_score": 60,
}


def make_job(**kwargs) -> Job:
    defaults = dict(
        id=1,
        hash="abc123",
        title="Desenvolvedor Full Stack",
        company="Empresa Teste",
        url="https://exemplo.com/vaga/1",
        source="gupy",
        description="Vaga para desenvolvedor PHP Laravel junior.",
        location="Salvador, BA",
        modality="Remoto",
    )
    defaults.update(kwargs)
    return Job(**defaults)


@pytest.mark.asyncio
class TestJobAnalyzer:
    def _make_analyzer(self, llm_response: str) -> JobAnalyzer:
        llm_mock = AsyncMock()
        llm_mock.complete = AsyncMock(return_value=llm_response)
        return JobAnalyzer(llm=llm_mock, profile=PROFILE)

    async def test_analise_com_score_alto(self):
        response = '''
        {
            "score": 85,
            "level_match": "sim",
            "tech_match": ["PHP", "Laravel"],
            "highlights": ["PHP e Laravel são requisitos", "Vaga junior"],
            "concerns": [],
            "summary": "Vaga muito compatível com o perfil."
        }
        '''
        analyzer = self._make_analyzer(response)
        result = await analyzer.analyze(make_job())
        assert result.score == 85
        assert result.level_match == "sim"
        assert "PHP" in result.tech_match
        assert "compatível" in result.summary

    async def test_analise_com_score_baixo(self):
        response = '''
        {
            "score": 20,
            "level_match": "não",
            "tech_match": [],
            "highlights": [],
            "concerns": ["Exige 10 anos de experiência", "Senior obrigatório"],
            "summary": "Vaga incompatível com o nível junior."
        }
        '''
        analyzer = self._make_analyzer(response)
        result = await analyzer.analyze(make_job())
        assert result.score == 20
        assert len(result.concerns) == 2

    async def test_resposta_com_markdown_é_parseada(self):
        response = '''```json
        {
            "score": 70,
            "level_match": "parcial",
            "tech_match": ["Vue.js"],
            "highlights": ["Vue.js presente"],
            "concerns": [],
            "summary": "Boa vaga, mas exige conhecimentos adicionais."
        }
        ```'''
        analyzer = self._make_analyzer(response)
        result = await analyzer.analyze(make_job())
        assert result.score == 70

    async def test_score_fora_dos_limites_é_corrigido(self):
        response = '{"score": 150, "level_match": "sim", "tech_match": [], "highlights": [], "concerns": [], "summary": "ok"}'
        analyzer = self._make_analyzer(response)
        result = await analyzer.analyze(make_job())
        assert result.score == 100

    async def test_falha_no_llm_retorna_score_zero(self):
        llm_mock = AsyncMock()
        llm_mock.complete = AsyncMock(side_effect=Exception("API indisponível"))
        analyzer = JobAnalyzer(llm=llm_mock, profile=PROFILE)
        result = await analyzer.analyze(make_job())
        assert result.score == 0
        assert "Erro" in result.summary
