# Job Hunter AI

Agente inteligente para monitoramento automático de vagas de emprego, com análise por IA (Groq), notificações via Telegram e deploy via Docker.

---

## Funcionalidades

- **Monitoramento automático** de vagas no LinkedIn e Gupy
- **Análise por IA** usando Groq — score 0-100 com justificativa
- **Anti-duplicatas** via hash SHA-256 (memória + banco)
- **Notificações no Telegram** com score visual e link direto
- **Histórico completo** em MySQL (vagas, notificações, logs de execução)

---

## Arquitetura

```
─ docker compose run job_hunter
            └── Orchestrator
                    ├── Carrega perfis (search_profiles.yaml)
                    └── Para cada perfil × coletor:
                            └── Pipeline
                                    ├── 1. Coletor (Gupy/LinkedIn)
                                    ├── 2. Deduplicador
                                    ├── 3. Persistência (MySQL)
                                    ├── 4. Análise IA (Groq)
                                    └── 5. Notificador (Telegram)
```

---

## Setup

### Pré-requisitos

- Docker e Docker Compose instalados
- MySQL com banco criado
- Bot do Telegram criado via [@BotFather](https://t.me/BotFather)
- Chave de API da Groq em [console.groq.com](https://console.groq.com)

### 1. Clone o repositório

```bash
git clone https://github.com/luizadorr/jobhunterai.git
cd jobhunterai
```

### 2. Configure o arquivo .env

```bash
cp .env.example .env
```

### 3. Crie o banco MySQL


### 4. Configure os perfis de busca

Edite `config/search_profiles.yaml` com seus critérios:

```yaml
profiles:
  - name: "Meu Perfil"
    enabled: true
    collectors: [gupy, linkedin]
    keywords: ["desenvolvedor full stack", "dev junior"]
    technologies: [PHP, Laravel, Vue.js]
    location: "Salvador, Bahia"
```

### 5. Build da imagem Docker

```bash
docker compose build
```

### 6. Teste manual

```bash
docker compose run --rm job_hunter
```

---

## Como Estender

### Adicionar um novo coletor

1. Crie `collectors/novo_site.py` herdando `BaseCollector`
2. Implemente o método `collect()`
3. Registre em `collectors/__init__.py`
4. Adicione ao `search_profiles.yaml`

### Adicionar um novo notificador

1. Crie `notifiers/discord.py` herdando `BaseNotifier`
2. Implemente `send()` e `send_error()`
3. Registre em `notifiers/__init__.py`

### Trocar o provedor de IA

1. Crie `ai/providers/openai_provider.py` herdando `BaseProvider`
2. Registre em `ai/providers/__init__.py`
3. Altere `provider_name` no `run.py` ou adicione variável ao `.env`

---

## Testes

```bash
pip install -r requirements.txt
pytest tests/ -v
```
