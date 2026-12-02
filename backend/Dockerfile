# Build from repository root:
#   docker build -f backend/Dockerfile -t brandshield-backend .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    HOME=/home/user \
    PATH="/home/user/.local/bin:${PATH}" \
    BRANDSHIELD_DATA_DIR=/tmp/brandshield-data \
    BRANDSHIELD_BENCHMARK_DIR=/app/benchmark \
    BRANDSHIELD_SHARED_DIR=/app/shared \
    BRANDSHIELD_TRUST_PROXY=true \
    BRANDSHIELD_TRUSTED_PROXY_HOPS=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

# Install system dependencies required by Playwright Chromium, Pillow, LightGBM, and zxing-cpp
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt \
    && playwright install chromium --with-deps \
    && rm -rf /var/lib/apt/lists/*

COPY backend/app /app/app
COPY benchmark/benchmark_results.json /app/benchmark/benchmark_results.json
COPY shared/api_contract.json /app/shared/api_contract.json

# HuggingFace Spaces / non-root container runs as uid 1000
RUN useradd -m -u 1000 user \
    && mkdir -p /tmp/brandshield-data /home/user/.cache \
    && chown -R user:user /app /tmp/brandshield-data /home/user /ms-playwright

USER user
EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
