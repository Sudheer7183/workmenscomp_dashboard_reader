#!/usr/bin/env bash
# AuditAI API — development startup
set -e

cd "$(dirname "$0")"

if [ ! -f .env ]; then
  echo "⚠  No .env found — copying .env.example"
  cp .env.example .env
fi

echo "▶  Starting AuditAI FastAPI (uvicorn) on http://localhost:8000"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --log-level info
