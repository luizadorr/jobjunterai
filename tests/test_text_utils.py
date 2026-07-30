"""
Testes para os utilitários de texto.
"""

import pytest
from utils.text_utils import normalize_text, generate_job_hash, truncate_text, clean_html, extract_salary


class TestNormalizeText:
    def test_remove_acentos(self):
        assert normalize_text("Programação") == "programacao"

    def test_minusculas(self):
        assert normalize_text("DESENVOLVEDOR") == "desenvolvedor"

    def test_espacos_multiplos(self):
        assert normalize_text("dev   full   stack") == "dev full stack"

    def test_string_vazia(self):
        assert normalize_text("") == ""


class TestGenerateJobHash:
    def test_hash_consistente(self):
        h1 = generate_job_hash("Dev Backend", "Empresa A", "https://exemplo.com/1")
        h2 = generate_job_hash("Dev Backend", "Empresa A", "https://exemplo.com/1")
        assert h1 == h2

    def test_hash_diferente_para_urls_distintas(self):
        h1 = generate_job_hash("Dev Backend", "Empresa A", "https://exemplo.com/1")
        h2 = generate_job_hash("Dev Backend", "Empresa A", "https://exemplo.com/2")
        assert h1 != h2

    def test_hash_insensivel_a_maiusculas(self):
        h1 = generate_job_hash("Dev Backend", "Empresa A", "https://EXEMPLO.COM/1")
        h2 = generate_job_hash("Dev Backend", "Empresa A", "https://exemplo.com/1")
        assert h1 == h2

    def test_retorna_string_64_chars(self):
        h = generate_job_hash("titulo", "empresa", "url")
        assert len(h) == 64


class TestTruncateText:
    def test_trunca_texto_longo(self):
        texto = "a" * 5000
        result = truncate_text(texto, max_chars=100)
        assert len(result) <= 103  # 100 + "..."
        assert result.endswith("...")

    def test_nao_trunca_texto_curto(self):
        texto = "texto curto"
        assert truncate_text(texto) == texto

    def test_string_vazia(self):
        assert truncate_text("") == ""


class TestCleanHtml:
    def test_remove_tags(self):
        assert clean_html("<p>Olá <b>mundo</b></p>") == "Olá mundo"

    def test_remove_entidades(self):
        result = clean_html("PHP &amp; Laravel")
        assert "&amp;" not in result

    def test_string_vazia(self):
        assert clean_html("") == ""


class TestExtractSalary:
    def test_extrai_faixa_salarial(self):
        text = "Salário: R$ 3.000 - R$ 5.000 mensais"
        result = extract_salary(text)
        assert result is not None
        assert "3.000" in result

    def test_sem_salario_retorna_none(self):
        assert extract_salary("Vaga para desenvolvedor backend") is None

    def test_string_vazia(self):
        assert extract_salary("") is None
