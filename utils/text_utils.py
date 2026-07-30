"""
Utilitários de manipulação de texto usados em todo o projeto.
"""

import hashlib
import re
import unicodedata


def normalize_text(text: str) -> str:
    """Remove acentos, espaços extras e converte para minúsculas."""
    if not text:
        return ""
    # Normaliza unicode → ASCII
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_text = nfkd.encode("ascii", "ignore").decode("ascii")
    # Minúsculas e strip
    return re.sub(r"\s+", " ", ascii_text.lower().strip())


def generate_job_hash(title: str, company: str, url: str) -> str:
    """
    Gera um hash SHA-256 único para identificar uma vaga.
    Usado pelo Deduplicator para evitar duplicatas.
    """
    raw = f"{normalize_text(title)}|{normalize_text(company)}|{url.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def truncate_text(text: str, max_chars: int = 3000) -> str:
    """Trunca texto para não exceder o limite de tokens do LLM."""
    if not text:
        return ""
    return text[:max_chars] + ("..." if len(text) > max_chars else "")


def clean_html(html: str) -> str:
    """Remove tags HTML e normaliza espaços."""
    if not html:
        return ""
    clean = re.sub(r"<[^>]+>", " ", html)
    clean = re.sub(r"&[a-zA-Z]+;", " ", clean)
    return re.sub(r"\s+", " ", clean).strip()


def extract_salary(text: str) -> str | None:
    """
    Tenta extrair faixa salarial de um texto livre.
    Retorna a string encontrada ou None.
    """
    if not text:
        return None
    patterns = [
        r"R\$\s*[\d.,]+\s*[-–a]\s*R\$\s*[\d.,]+",
        r"R\$\s*[\d.,]+",
        r"[\d.,]+\s*[-–]\s*[\d.,]+\s*reais",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    return None
