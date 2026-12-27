#!/bin/sh
# Start command for the Render web service (see backend/render.yaml).
set -e

alembic upgrade head

# Public demo: load the demo data once. A failed seed must not stop the API.
if [ "${SEED_DEMO:-false}" = "true" ]; then
    python -m scripts.seed || echo "Demo seed failed; continuing without it."
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips='*'
