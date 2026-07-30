# ─── Stage 1: Builder ─────────────────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /app

# Instala dependências de sistema para compilar pacotes
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir --prefix=/install -r requirements.txt


# ─── Stage 2: Runtime ─────────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# Copia dependências do builder
COPY --from=builder /install /usr/local

# Dependências de sistema para Playwright (Chromium)
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Chromium deps
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libx11-6 \
    libxcomposite1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    libxshmfence1 \
    # Utilitários
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Instala Playwright e baixa apenas o Chromium
RUN playwright install chromium

# Copia código-fonte
COPY . .

# Cria diretório de logs
RUN mkdir -p /app/logs

# Usuário não-root por segurança
RUN useradd -m -u 1000 hunter && chown -R hunter:hunter /app
USER hunter

# Variáveis de ambiente padrão
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    LOG_DIR=/app/logs

ENTRYPOINT ["python", "run.py"]
