"""
JobAnalyzer — analisa vagas com IA e retorna score + reasoning.
"""

import json
import re
from dataclasses import dataclass, field

from collectors.base import RawJob
from utils.logger import logger
from utils.text_utils import truncate_text
from .facade import LLMFacade
from .prompts import JOB_ANALYSIS_SYSTEM, build_job_analysis_prompt


@dataclass
class AnalysisResult:
    """Resultado da análise de uma vaga pela IA."""
    score: int
    summary: str
    level_match: str = "parcial"
    tech_match: list[str] = field(default_factory=list)
    highlights: list[str] = field(default_factory=list)
    concerns: list[str] = field(default_factory=list)
    raw_response: str = ""


class JobAnalyzer:
    """
    Analisa vagas de emprego usando o LLM configurado.

    Converte a resposta JSON do LLM em AnalysisResult tipado.
    Trata respostas malformadas com fallback seguro.
    """

    def __init__(self, llm: LLMFacade, profile: dict):
        self.llm = llm
        self.profile = profile

    async def analyze(self, job: RawJob) -> AnalysisResult:
        """
        Analisa uma vaga e retorna o resultado com score e justificativa.

        Args:
            job: Instância do model Job com dados da vaga

        Returns:
            AnalysisResult com score de 0-100 e detalhes da análise
        """
        prompt = build_job_analysis_prompt(
            job_title=job.title,
            company=job.company,
            location=job.location,
            modality=job.modality,
            description=truncate_text(job.description or "", 2500),
            salary=job.salary,
            desired_technologies=self.profile.get("technologies", []),
            experience_levels=self.profile.get("experience_levels", []),
            boost_keywords=self.profile.get("boost_keywords", []),
            penalty_keywords=self.profile.get("penalty_keywords", []),
        )

        logger.debug(f"[Analyzer] Analisando vaga: '{job.title}' @ {job.company}")

        try:
            raw = await self.llm.complete(
                prompt=prompt,
                system=JOB_ANALYSIS_SYSTEM,
                max_tokens=512,
                temperature=0.1,
            )
            result = self._parse_response(raw)
            logger.info(
                f"[Analyzer] '{job.title}' @ {job.company} → score={result.score} | {result.summary[:80]}"
            )
            return result

        except Exception as e:
            logger.error(f"[Analyzer] Falha ao analisar '{job.title}': {e}")
            # Retorna score neutro em caso de falha para não bloquear o pipeline
            return AnalysisResult(
                score=0,
                summary=f"Erro na análise: {str(e)[:100]}",
                raw_response="",
            )

    def _parse_response(self, raw: str) -> AnalysisResult:
        """
        Faz parse do JSON retornado pelo LLM.
        Trata casos onde o modelo adiciona markdown ou texto extra.
        """
        # Remove blocos de markdown se presentes
        clean = re.sub(r"```(?:json)?", "", raw).strip()
        # Extrai apenas o objeto JSON
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if not match:
            raise ValueError(f"Resposta do LLM não contém JSON válido: {raw[:200]}")

        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON malformado na resposta do LLM: {e}")

        score = int(data.get("score", 0))
        score = max(0, min(100, score))   # garante 0-100

        return AnalysisResult(
            score=score,
            summary=str(data.get("summary", "Sem resumo disponível")),
            level_match=str(data.get("level_match", "parcial")),
            tech_match=list(data.get("tech_match", [])),
            highlights=list(data.get("highlights", [])),
            concerns=list(data.get("concerns", [])),
            raw_response=raw,
        )
