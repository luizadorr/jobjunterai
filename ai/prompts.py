"""
Templates de prompt centralizados.
Toda engenharia de prompt do projeto está aqui para fácil manutenção.
"""

JOB_ANALYSIS_SYSTEM = """Você é um assistente especializado em análise de vagas de emprego.
Seu objetivo é avaliar se uma vaga é compatível com o perfil do candidato.
Seja objetivo, criterioso e honesto. Responda APENAS em JSON válido, sem markdown."""


def build_job_analysis_prompt(
    job_title: str,
    company: str,
    location: str | None,
    modality: str | None,
    description: str | None,
    salary: str | None,
    # Perfil do candidato
    desired_technologies: list[str],
    experience_levels: list[str],
    boost_keywords: list[str],
    penalty_keywords: list[str],
) -> str:
    """
    Monta o prompt de análise de uma vaga com base no perfil do candidato.
    Retorna um JSON com score (0-100) e reasoning.
    """
    desc_section = f"\nDescrição:\n{description[:2500]}" if description else "\nDescrição: não informada"
    salary_section = f"\nSalário: {salary}" if salary else ""

    tech_str = ", ".join(desired_technologies) if desired_technologies else "não especificadas"
    level_str = ", ".join(experience_levels) if experience_levels else "qualquer"
    boost_str = ", ".join(boost_keywords) if boost_keywords else "nenhuma"
    penalty_str = ", ".join(penalty_keywords) if penalty_keywords else "nenhuma"

    return f"""Analise a seguinte vaga de emprego e retorne um JSON com a estrutura abaixo.

## VAGA
Título: {job_title}
Empresa: {company}
Localização: {location or "não informada"}
Modalidade: {modality or "não informada"}{salary_section}{desc_section}

## PERFIL DO CANDIDATO
- Nível de experiência desejado: {level_str}
- Tecnologias de interesse: {tech_str}
- Palavras que aumentam a relevância: {boost_str}
- Palavras que reduzem a relevância: {penalty_str}

## INSTRUÇÕES DE ANÁLISE
1. Avalie se a vaga condiz com o nível de experiência desejado.
2. Verifique se as tecnologias mencionadas na vaga coincidem com as de interesse.
3. Considere localização e modalidade como fatores de qualidade.
4. Penalize fortemente vagas que exijam muito mais experiência do que o perfil.
5. Atribua um score de 0 a 100 onde:
   - 0-39: Vaga incompatível
   - 40-59: Vaga pouco relevante
   - 60-79: Vaga relevante
   - 80-100: Vaga muito relevante

## RESPOSTA (JSON puro, sem markdown)
{{
  "score": <número inteiro de 0 a 100>,
  "level_match": <"sim" | "parcial" | "não">,
  "tech_match": <lista de tecnologias da vaga que coincidem com o perfil>,
  "highlights": <lista de pontos positivos da vaga>,
  "concerns": <lista de pontos de atenção ou negativos>,
  "summary": <resumo em 1-2 frases explicando o score>
}}"""
