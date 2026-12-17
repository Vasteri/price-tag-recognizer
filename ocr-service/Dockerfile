FROM python:3.12-slim-bookworm

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/app \
    PADDLE_PDX_CACHE_HOME=/opt/paddle-cache

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir paddlepaddle==3.3.1 \
        -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ \
    && pip install --no-cache-dir -r requirements.txt

RUN groupadd -g 1000 app \
    && useradd -u 1000 -g 1000 -m -s /sbin/nologin app \
    && mkdir -p /opt/paddle-cache /shared/uploads /shared/results \
    && chown -R 1000:1000 /opt/paddle-cache /shared /home/app /app

USER 1000:1000

COPY --chown=1000:1000 ./src ./src

# Предзагружаем модели на этапе сборки, чтобы сервис не ходил в сеть при работе.
RUN python -c "from src.ocr import OCRService; OCRService()"

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
