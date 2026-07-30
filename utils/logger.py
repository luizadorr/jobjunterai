"""
Logger centralizado usando loguru.
Escreve no console e em arquivo com rotação diária.
"""

import sys
from pathlib import Path
from loguru import logger as _logger
from config.settings import get_settings


def setup_logger() -> None:
    """Configura o logger global da aplicação."""
    settings = get_settings()
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    # Remove handler padrão do loguru
    _logger.remove()

    # Console — colorido e legível
    _logger.add(
        sys.stdout,
        level=settings.log_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{line}</cyan> — "
            "<level>{message}</level>"
        ),
        colorize=True,
    )

    # Arquivo — rotação diária, retenção de 30 dias
    _logger.add(
        log_dir / "job_hunter_{time:YYYY-MM-DD}.log",
        level=settings.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}",
        rotation="00:00",
        retention="30 days",
        encoding="utf-8",
        enqueue=True,          # thread-safe
    )

    # Arquivo separado apenas para erros
    _logger.add(
        log_dir / "errors.log",
        level="ERROR",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}\n{exception}",
        rotation="10 MB",
        retention="60 days",
        encoding="utf-8",
        enqueue=True,
    )


# Exporta o logger configurado para uso em todo o projeto
setup_logger()
logger = _logger
