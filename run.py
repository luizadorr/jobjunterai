"""
Job Hunter AI — Entrypoint principal.

Chamado pelo cron job ou diretamente:
    python run.py

O script inicializa o Orchestrator e executa o ciclo completo.
Em caso de erro crítico, notifica via Telegram e registra no log.
"""

import asyncio
import sys
from pathlib import Path

# Garante que o diretório raiz do projeto está no path
sys.path.insert(0, str(Path(__file__).parent))

from core.orchestrator import Orchestrator
from utils.logger import logger


async def main() -> None:
    try:
        orchestrator = Orchestrator(provider_name="groq")
        await orchestrator.run()
    except KeyboardInterrupt:
        logger.info("Execução interrompida pelo usuário.")
    except Exception as e:
        logger.critical(f"Erro crítico na execução: {e}", exc_info=True)
        # Tenta notificar via Telegram mesmo em caso de crash
        try:
            from notifiers.telegram import TelegramNotifier
            notifier = TelegramNotifier()
            await notifier.send_error(f"Erro crítico: {str(e)[:400]}")
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
