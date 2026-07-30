"""
Gerenciamento de conexão com o banco de dados MySQL.
Fornece engine, SessionFactory e context manager de sessão.
"""

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from config.settings import get_settings
from models import Base
from utils.logger import logger


def _build_engine():
    settings = get_settings()
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,          # verifica conexão antes de usar
        pool_recycle=3600,           # recicla conexões a cada 1h
        pool_size=5,
        max_overflow=10,
        echo=False,
    )
    return engine


# Engine singleton
_engine = None
_SessionFactory = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = _build_engine()
    return _engine


def get_session_factory() -> sessionmaker:
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(
            bind=get_engine(),
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _SessionFactory


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Context manager que fornece uma sessão SQLAlchemy com
    commit automático em caso de sucesso e rollback em exceções.

    Uso:
        with get_session() as session:
            session.add(job)
    """
    factory = get_session_factory()
    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """
    Cria todas as tabelas no banco de dados se não existirem.
    Chamado na inicialização do agente.
    """
    engine = get_engine()
    logger.info("Inicializando banco de dados...")
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Conexão com MySQL estabelecida com sucesso.")
        Base.metadata.create_all(engine)
        logger.info("Tabelas verificadas/criadas com sucesso.")
    except Exception as e:
        logger.error(f"Falha ao inicializar banco de dados: {e}")
        raise
