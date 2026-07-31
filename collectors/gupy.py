"""
Coletor Gupy — consome a API pública da Gupy.
A Gupy expõe endpoints REST que não requerem autenticação para leitura.
"""

import asyncio
import random
from typing import Any

import httpx

from config.settings import get_settings
from utils.logger import logger
from utils.text_utils import clean_html, extract_salary
from .base import BaseCollector, RawJob


GUPY_API_BASE = "https://portal.api.gupy.io/api/job"
GUPY_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Accept-Language": "pt-BR,pt;q=0.9",
}
RESULTS_PER_PAGE = 20
MAX_PAGES = 5


class GupyCollector(BaseCollector):
    """
    Coletor de vagas da plataforma Gupy.

    Estratégia:
        - Itera sobre keywords e faz requests paginados à API pública.
        - Respeita delay configurável entre requests.
        - Retorna lista de RawJob com todos os campos disponíveis.
    """

    name = "gupy"

    def __init__(self):
        self.settings = get_settings()

    async def collect(
        self,
        keywords: list[str],
        locations: list[str],
        **kwargs,
    ) -> list[RawJob]:
        all_jobs: list[RawJob] = []
        seen_ids: set[str] = set()

        async with httpx.AsyncClient(
            headers=GUPY_HEADERS,
            timeout=30.0,
            follow_redirects=True,
        ) as client:
            for keyword in keywords:
                for location in locations:
                    logger.info(f"[Gupy] Buscando: '{keyword}' em '{location}'")
                    jobs = await self._search_keyword(client, keyword, location, seen_ids)
                    all_jobs.extend(jobs)
                    logger.info(f"[Gupy] '{keyword}' / '{location}' → {len(jobs)} vagas novas")
                    await self._sleep()

        logger.info(f"[Gupy] Total coletado: {len(all_jobs)} vagas")
        return all_jobs

    async def _search_keyword(
        self,
        client: httpx.AsyncClient,
        keyword: str,
        location: str,
        seen_ids: set[str],
    ) -> list[RawJob]:
        jobs: list[RawJob] = []
        city = self._extract_city(location)

        for page in range(1, MAX_PAGES + 1):
            params: dict[str, Any] = {
                "jobName": keyword,
                "offset": (page - 1) * RESULTS_PER_PAGE,
                "limit": RESULTS_PER_PAGE,
            }
            if city:
                params["city"] = city

            try:
                response = await client.get(GUPY_API_BASE, params=params)
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPStatusError as e:
                logger.warning(f"[Gupy] HTTP {e.response.status_code} para '{keyword}' p.{page}")
                break
            except Exception as e:
                logger.error(f"[Gupy] Erro na request '{keyword}' p.{page}: {e}")
                break

            results = data.get("data", [])
            if not results:
                break

            for item in results:
                raw = self._parse_job(item)
                if raw and raw.external_id not in seen_ids:
                    seen_ids.add(raw.external_id)
                    jobs.append(raw)

            # Se veio menos que o limite, não há mais páginas
            if len(results) < RESULTS_PER_PAGE:
                break

            await self._sleep()

        return jobs

    def _parse_job(self, item: dict) -> RawJob | None:
        """Converte um item da API Gupy em RawJob."""
        try:
            job_id = str(item.get("id", ""))
            title = item.get("name", "").strip()
            company = (
                item.get("careerPageName")
                or item.get("company", {}).get("name", "")
                or "Empresa não informada"
            )

            # Monta URL da vaga
            career_page = item.get("careerPageCustomDomain") or item.get("careerPageName", "")
            slug = item.get("jobCode") or job_id
            if career_page:
                url = f"https://{career_page}.gupy.io/jobs/{slug}"
            else:
                url = f"https://portal.gupy.io/job/{job_id}"

            # Localização
            city = item.get("city", "")
            state = item.get("state", "")
            country = item.get("country", "")
            location_parts = [p for p in [city, state, country] if p]
            location = ", ".join(location_parts) if location_parts else None

            # Modalidade
            workplace = item.get("workplaceType", "").lower()
            modality_map = {
                "remote": "Remoto",
                "hybrid": "Híbrido",
                "on-site": "Presencial",
                "presential": "Presencial",
            }
            modality = modality_map.get(workplace)

            # Descrição
            description_html = item.get("description", "") or ""
            description = clean_html(description_html)

            salary = extract_salary(description)

            return RawJob(
                title=title,
                company=str(company),
                url=url,
                source="gupy",
                location=location,
                modality=modality,
                salary=salary,
                description=description,
                external_id=job_id,
                posted_at=item.get("publishedDate"),
            )
        except Exception as e:
            logger.warning(f"[Gupy] Erro ao parsear vaga: {e} | item={item.get('id')}")
            return None

    async def _sleep(self) -> None:
        delay = random.uniform(
            self.settings.collector_request_delay_min,
            self.settings.collector_request_delay_max,
        )
        await asyncio.sleep(delay)

    @staticmethod
    def _extract_city(location: str) -> str:
        """Extrai apenas o nome da cidade de 'Salvador, Bahia'."""
        if "," in location:
            return location.split(",")[0].strip()
        return location.strip()
