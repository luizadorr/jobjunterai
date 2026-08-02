"""
Persistência leve de hashes de vagas já processadas.
Usa um arquivo JSON com TTL de 5 dias por entrada.
"""

import json
from datetime import date, timedelta
from pathlib import Path

TTL_DAYS = 5
_DEFAULT_PATH = Path(__file__).parent.parent / "data" / "seen_hashes.json"


class SeenHashes:
    """
    Armazena hashes de vagas vistas para evitar reprocessamento entre execuções.
    Entradas mais antigas que TTL_DAYS são removidas automaticamente na carga.
    """

    def __init__(self, path: Path = _DEFAULT_PATH):
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, str] = self._load()
        self._prune()

    def _load(self) -> dict[str, str]:
        if self._path.exists():
            try:
                return json.loads(self._path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _prune(self) -> None:
        cutoff = (date.today() - timedelta(days=TTL_DAYS)).isoformat()
        before = len(self._data)
        self._data = {h: d for h, d in self._data.items() if d >= cutoff}
        pruned = before - len(self._data)
        if pruned:
            from utils.logger import logger
            logger.debug(f"[SeenHashes] {pruned} hashes expirados removidos (TTL={TTL_DAYS}d)")

    def contains(self, hash_: str) -> bool:
        return hash_ in self._data

    def add(self, hash_: str) -> None:
        self._data[hash_] = date.today().isoformat()

    def save(self) -> None:
        self._path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
