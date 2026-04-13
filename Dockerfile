# ─── Stage 1: Builder ────────────────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /app

# Install build deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ && \
    rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies into a prefix
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --prefix=/install --no-cache-dir -r requirements.txt

# ─── Stage 2: Runtime ────────────────────────────────────────────────────────
FROM python:3.11-slim

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy full application source
COPY . .

# Create directory for persistent DB + model storage
RUN mkdir -p /data/ml_model && \
    chmod -R 777 /data

# Environment defaults (override via docker-compose or -e flags)
ENV FLASK_ENV=production \
    SECRET_KEY=change-me-in-production-please \
    DATABASE_URL=sqlite:////data/careersense.db \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Expose Flask port
EXPOSE 5000

# Health-check so Docker knows when the app is ready
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/')" || exit 1

# Entrypoint: run gunicorn if available, else flask dev server
CMD ["python", "app.py"]
