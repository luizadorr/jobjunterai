"""
Coletor LinkedIn — usa Playwright para navegar e coletar vagas.

Estratégia adotada:
    - Busca via URL pública de jobs do LinkedIn (sem login para listagem).
    - Login opcional para acessar descrição completa.
    - Delays aleatórios e user-agent real para reduzir bloqueios.

AVISO: Scraping do LinkedIn viola os Termos de Serviço da plataforma.
Use com responsabilidade e moderação (baixa frequência de execução).
"""

import asyncio
import random
from urllib.parse import urlencode, quote_plus

from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeout

from config.settings import get_settings
from utils.logger import logger
from utils.text_utils import clean_html, extract_salary
from .base import BaseCollector, RawJob


LINKEDIN_JOBS_URL = "https://www.linkedin.com/jobs/search/"
MAX_JOBS_PER_KEYWORD = 25
PAGE_LOAD_TIMEOUT = 20_000   # ms


class LinkedInCollector(BaseCollector):
    """
    Coletor de vagas do LinkedIn via Playwright (headless Chromium).

    Não requer login para coletar listagem básica.
    Login melhora acesso à descrição completa, mas aumenta risco de bloqueio.
    """

    name = "linkedin"

    def __init__(self):
        self.settings = get_settings()

    async def collect(
        self,
        keywords: list[str],
        locations: list[str],
        **kwargs,
    ) -> list[RawJob]:
        all_jobs: list[RawJob] = []
        seen_urls: set[str] = set()

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-blink-features=AutomationControlled",
                ],
            )
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1366, "height": 768},
                locale="pt-BR",
            )

            # Oculta sinais de automação
            await context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )

            page = await context.new_page()

            for keyword in keywords:
                for location in locations:
                    logger.info(f"[LinkedIn] Buscando: '{keyword}' em '{location}'")
                    try:
                        jobs = await self._search_keyword(page, keyword, location, seen_urls)
                        all_jobs.extend(jobs)
                        logger.info(f"[LinkedIn] '{keyword}' / '{location}' → {len(jobs)} vagas novas")
                    except Exception as e:
                        logger.error(f"[LinkedIn] Erro ao buscar '{keyword}' em '{location}': {e}")
                    await self._sleep(3, 6)

            await browser.close()

        logger.info(f"[LinkedIn] Total coletado: {len(all_jobs)} vagas")
        return all_jobs

    async def _search_keyword(
        self,
        page: Page,
        keyword: str,
        location: str,
        seen_urls: set[str],
    ) -> list[RawJob]:
        jobs: list[RawJob] = []

        params = {
            "keywords": keyword,
            "location": location,
            "geoId": "106057199",  # Brasil — força resultados do Brasil
            "f_TPR": "r86400",     # últimas 24h
            "sortBy": "DD",        # mais recentes
        }
        url = f"{LINKEDIN_JOBS_URL}?{urlencode(params)}"

        try:
            await page.goto(url, timeout=PAGE_LOAD_TIMEOUT, wait_until="domcontentloaded")
            await self._sleep(2, 4)
        except PlaywrightTimeout:
            logger.warning(f"[LinkedIn] Timeout ao carregar página de busca: {url}")
            return jobs

        # Aguarda lista de vagas carregar
        try:
            await page.wait_for_selector(
                "ul.jobs-search__results-list, .job-search-card",
                timeout=10_000,
            )
        except PlaywrightTimeout:
            logger.warning("[LinkedIn] Lista de vagas não encontrada — possível bloqueio.")
            return jobs

        # Scroll para carregar mais vagas (lazy loading)
        await self._scroll_page(page)

        # Extrai cards de vagas — tenta múltiplos seletores para resiliência
        job_cards = await page.query_selector_all(
            "li.jobs-search__results-list > div, "
            ".job-search-card, "
            ".base-card, "
            "[data-entity-urn*='jobPosting']"
        )

        logger.debug(f"[LinkedIn] {len(job_cards)} cards encontrados para '{keyword}'")

        for card in job_cards[:MAX_JOBS_PER_KEYWORD]:
            raw = await self._parse_card(card)
            if raw and raw.url not in seen_urls:
                seen_urls.add(raw.url)
                jobs.append(raw)

        return jobs

    async def _parse_card(self, card) -> RawJob | None:
        """Extrai dados de um card de vaga do LinkedIn."""
        try:
            title = await self._get_text(card, [
                "h3.base-search-card__title",
                ".job-search-card__title",
                "h3.job-card-list__title",
                "h3",
            ])
            if not title:
                return None

            company = await self._get_text(card, [
                "h4.base-search-card__subtitle",
                ".job-search-card__company-name",
                "h4.job-card-container__company-name",
                "h4",
            ]) or "Empresa não informada"

            location = await self._get_text(card, [
                ".job-search-card__location",
                ".base-search-card__metadata span",
                ".job-card-container__metadata-item",
                "[class*='location']",
            ])

            href = await self._get_attr(card, [
                "a.base-card__full-link",
                "a[href*='/jobs/view/']",
                "a[href*='linkedin.com/jobs/']",
            ], "href")
            if not href or "linkedin.com/jobs" not in href:
                return None
            job_url = href.split("?")[0]

            date_el = await card.query_selector("time")
            posted_at = await date_el.get_attribute("datetime") if date_el else None

            modality = self._detect_modality(location or "")

            return RawJob(
                title=title,
                company=company,
                url=job_url,
                source="linkedin",
                location=location,
                modality=modality,
                posted_at=posted_at,
            )
        except Exception as e:
            logger.debug(f"[LinkedIn] Erro ao parsear card: {e}")
            return None

    async def _get_text(self, el, selectors: list[str]) -> str | None:
        """Tenta cada seletor em ordem e retorna o primeiro texto não-vazio encontrado."""
        for sel in selectors:
            try:
                child = await el.query_selector(sel)
                if child:
                    text = (await child.inner_text()).strip()
                    if text:
                        return text
            except Exception:
                continue
        return None

    async def _get_attr(self, el, selectors: list[str], attr: str) -> str | None:
        """Tenta cada seletor em ordem e retorna o primeiro atributo não-vazio encontrado."""
        for sel in selectors:
            try:
                child = await el.query_selector(sel)
                if child:
                    val = await child.get_attribute(attr)
                    if val:
                        return val
            except Exception:
                continue
        return None

    @staticmethod
    def _detect_modality(location: str) -> str | None:
        loc_lower = location.lower()
        if "remot" in loc_lower:
            return "Remoto"
        if "híbrid" in loc_lower or "hibrid" in loc_lower:
            return "Híbrido"
        return None

    async def _scroll_page(self, page: Page, scrolls: int = 3) -> None:
        """Faz scroll para acionar lazy loading de vagas."""
        for _ in range(scrolls):
            await page.evaluate("window.scrollBy(0, window.innerHeight)")
            await self._sleep(1, 2)

    @staticmethod
    async def _sleep(min_s: float = 2, max_s: float = 5) -> None:
        await asyncio.sleep(random.uniform(min_s, max_s))
