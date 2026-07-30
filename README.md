# 🎯 Job Hunter AI

Agente inteligente para monitoramento automático de vagas de emprego, com análise por IA (Groq), notificações via Telegram e deploy via Docker na VPS.

---

## ✨ Funcionalidades

- **Monitoramento automático** de vagas no LinkedIn e Gupy
- **Análise por IA** usando Groq (llama3) — score 0-100 com justificativa
- **Anti-duplicatas** via hash SHA-256 (memória + banco)
- **Notificações no Telegram** com score visual e link direto
- **Histórico completo** em MySQL (vagas, notificações, logs de execução)
- **Execução via cron** na VPS, containerizado com Docker
- **Arquitetura extensível** — novos coletores, notificadores e providers em minutos

---

## 🏗️ Arquitetura

```
Cron Job (VPS)
    └── docker compose run job_hunter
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

## 🚀 Setup

### Pré-requisitos

- Docker e Docker Compose instalados na VPS
- MySQL rodando na VPS com banco criado
- Bot do Telegram criado via [@BotFather](https://t.me/BotFather)
- Chave de API da Groq em [console.groq.com](https://console.groq.com)

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/job_hunter_ai.git
cd job_hunter_ai
```

### 2. Configure o arquivo .env

```bash
cp .env.example .env
nano .env   # preencha todas as variáveis
```

| Variável | Descrição |
|---|---|
| `DB_HOST` | `host.docker.internal` (acessa MySQL da VPS) |
| `DB_NAME` | Nome do banco MySQL |
| `DB_USER` / `DB_PASSWORD` | Credenciais MySQL |
| `GROQ_API_KEY` | Chave da API Groq |
| `GROQ_MODEL` | Modelo (padrão: `llama3-70b-8192`) |
| `TELEGRAM_BOT_TOKEN` | Token do bot Telegram |
| `TELEGRAM_CHAT_ID` | ID do seu chat/canal |
| `LINKEDIN_EMAIL` / `LINKEDIN_PASSWORD` | Credenciais LinkedIn (opcional) |
| `AI_MINIMUM_SCORE` | Score mínimo para notificar (padrão: 60) |

### 3. Crie o banco MySQL

```sql
CREATE DATABASE job_hunter CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'job_hunter_user'@'%' IDENTIFIED BY 'sua_senha';
GRANT ALL PRIVILEGES ON job_hunter.* TO 'job_hunter_user'@'%';
FLUSH PRIVILEGES;
```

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
    # ... (ver arquivo completo)
```

### 5. Build da imagem Docker

```bash
docker compose build
```

### 6. Teste manual

```bash
docker compose run --rm job_hunter
```

### 7. Agende o cron na VPS

```bash
crontab -e
```

Adicione (executa a cada 30 minutos):
```
*/30 * * * * cd /caminho/para/job_hunter_ai && docker compose run --rm job_hunter >> /var/log/job_hunter_cron.log 2>&1
```

---

## 📁 Estrutura do Projeto

```
job_hunter_ai/
├── run.py                      # Entrypoint
├── config/
│   ├── settings.py             # Configurações (lê .env)
│   └── search_profiles.yaml   # Perfis de busca
├── collectors/
│   ├── base.py                 # Interface BaseCollector
│   ├── gupy.py                 # Coletor Gupy (API pública)
│   └── linkedin.py             # Coletor LinkedIn (Playwright)
├── ai/
│   ├── facade.py               # LLMFacade (troca de provider)
│   ├── providers/
│   │   └── groq_provider.py    # Implementação Groq
│   ├── analyzer.py             # Análise e pontuação de vagas
│   └── prompts.py              # Templates de prompt
├── models/                     # SQLAlchemy ORM
├── repository/                 # Camada de acesso ao banco
├── notifiers/
│   └── telegram.py             # Notificador Telegram
├── core/
│   ├── orchestrator.py         # Coordenador principal
│   ├── pipeline.py             # Pipeline de processamento
│   └── deduplicator.py         # Anti-duplicatas
└── utils/
    ├── logger.py               # Logging com loguru
    └── text_utils.py           # Utilitários de texto
```

---

## 🔧 Como Estender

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

## 🗄️ Tabelas do Banco

| Tabela | Descrição |
|---|---|
| `jobs` | Vagas coletadas com score IA |
| `notifications` | Registro de notificações enviadas |
| `run_logs` | Log de cada execução do cron |

---

## 🧪 Testes

```bash
pip install -r requirements.txt
pytest tests/ -v
```

---

## ⚠️ Avisos

- O scraping do LinkedIn viola os Termos de Serviço da plataforma. Use com moderação e baixa frequência.
- Mantenha o `.env` fora do controle de versão (já está no `.gitignore`).
- Rotacione as credenciais do LinkedIn periodicamente se usar o coletor.
