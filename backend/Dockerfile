# Python 3.12: the Kokoro TTS package supports 3.10-3.12.
FROM python:3.12-slim

# Set INSTALL_TTS=false for a small image that uses browser speech instead of Kokoro.
ARG INSTALL_TTS=true

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# Install dependencies first so Docker caches these layers between code changes.
COPY requirements.txt requirements-tts.txt ./
RUN pip install -r requirements.txt

RUN if [ "$INSTALL_TTS" = "true" ]; then \
      apt-get update && apt-get install -y --no-install-recommends espeak-ng && rm -rf /var/lib/apt/lists/* && \
      pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu && \
      pip install -r requirements-tts.txt ; \
    fi

# Kokoro's English phonemizer needs this spaCy model. Install the wheel directly (spaCy's own
# download CLI breaks with recent PyTorch) at build time, instead of on the first request.
RUN if [ "$INSTALL_TTS" = "true" ]; then \
      pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl ; \
    fi

COPY . .

# Run as a non-root user. The cache folder holds the downloaded Kokoro model.
RUN useradd --create-home appuser && mkdir -p /app/.cache && chown -R appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"

# Apply pending migrations, then start the API.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
