"""
Notificador Telegram — envia alertas de vagas via bot do Telegram.
Mensagens formatadas com Markdown, score visual e link direto para a vaga.
"""

import asyncio
from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from collectors.base import RawJob
from config.settings import get_settings
from utils.logger import logger
from .base import BaseNotifier


def _score_emoji(score: float) -> str:
    """Converte score numérico em emoji visual."""
    if score >= 80:
        return "🔥"
    elif score >= 60:
        return "✅"
    elif score >= 40:
        return "🟡"
    else:
        return "❌"


def _score_bar(score: float, length: int = 10) -> str:
    """Gera barra de progresso visual para o score."""
    filled = round((score / 100) * length)
    return "█" * filled + "░" * (length - filled)


def _source_label(source: str) -> str:
    labels = {
        "gupy": "🟣 Gupy",
        "linkedin": "🔵 LinkedIn",
    }
    return labels.get(source.lower(), f"🔗 {source.capitalize()}")


class TelegramNotifier(BaseNotifier):
    """
    Envia notificações de vagas via bot do Telegram.

    Formato da mensagem:
        🔥 VAGA ENCONTRADA
        ────────────────
        📌 Título | Empresa
        📍 Local | Modalidade
        💰 Salário (se disponível)
        🤖 Score IA: 85/100 ██████████░
        💬 Resumo da IA
        🔗 Ver vaga
    """

    name = "telegram"

    def __init__(self):
        settings = get_settings()
        self._bot = Bot(token=settings.telegram_bot_token)
        self._chat_id = settings.telegram_chat_id

    async def send(self, job: RawJob) -> bool:
        """Envia notificação formatada de uma vaga."""
        message = self._format_job_message(job)
        return await self._send_message(message)

    async def send_error(self, message: str) -> bool:
        """Envia alerta de erro do sistema."""
        text = f"⚠️ *Job Hunter AI — Erro*\n\n`{message[:500]}`"
        return await self._send_message(text)

    async def send_summary(self, stats: dict) -> bool:
        """Envia resumo de execução ao final do ciclo."""
        text = (
            f"📊 *Job Hunter AI — Resumo da Execução*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🔍 Vagas coletadas: `{stats.get('collected', 0)}`\n"
            f"🆕 Vagas novas: `{stats.get('new', 0)}`\n"
            f"🤖 Vagas analisadas: `{stats.get('analyzed', 0)}`\n"
            f"🔔 Vagas notificadas: `{stats.get('notified', 0)}`\n"
            f"⏱️ Duração: `{stats.get('duration', '—')}`"
        )
        return await self._send_message(text)

    def _format_job_message(self, job: RawJob) -> str:
        score = job.ai_score or 0
        emoji = _score_emoji(score)
        bar = _score_bar(score)
        source = _source_label(job.source)

        lines = [
            f"{emoji} *VAGA ENCONTRADA*",
            "━━━━━━━━━━━━━━━━━━━━",
            f"📌 *{self._escape(job.title)}*",
            f"🏢 {self._escape(job.company)}",
        ]

        if job.location:
            loc_line = f"📍 {self._escape(job.location)}"
            if job.modality:
                loc_line += f" • {self._escape(job.modality)}"
            lines.append(loc_line)
        elif job.modality:
            lines.append(f"📍 {self._escape(job.modality)}")

        if job.salary:
            lines.append(f"💰 {self._escape(job.salary)}")

        lines.append(f"\n🤖 *Score IA:* `{int(score)}/100` {bar}")

        if job.ai_reasoning:
            # Extrai apenas o summary do reasoning
            summary = job.ai_reasoning[:300]
            lines.append(f"💬 _{self._escape(summary)}_")

        lines.append(f"\n🔎 {source}")
        lines.append(f"🔗 [Ver vaga]({job.url})")

        return "\n".join(lines)

    async def _send_message(self, text: str) -> bool:
        try:
            await self._bot.send_message(
                chat_id=self._chat_id,
                text=text,
                parse_mode=ParseMode.MARKDOWN,
                disable_web_page_preview=False,
            )
            logger.debug(f"[Telegram] Mensagem enviada com sucesso.")
            return True
        except TelegramError as e:
            logger.error(f"[Telegram] Falha ao enviar mensagem: {e}")
            return False
        except Exception as e:
            logger.error(f"[Telegram] Erro inesperado: {e}")
            return False

    @staticmethod
    def _escape(text: str) -> str:
        """Escapa caracteres especiais do Markdown do Telegram."""
        if not text:
            return ""
        # Escapa apenas os que quebram o Markdown básico
        for char in ["_", "*", "`"]:
            text = text.replace(char, f"\\{char}")
        return text
