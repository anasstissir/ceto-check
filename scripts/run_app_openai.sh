#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  echo "ERROR: OPENAI_API_KEY is not set."
  echo "Export it first, for example:"
  echo "export OPENAI_API_KEY='sk-...'"
  exit 1
fi

echo "Starting app with OpenAI backend on http://127.0.0.1:8080"
echo "Optional: export OPENAI_MODEL='gpt-4.1-mini'"
PYTHONPATH=src python3 -m certo_engine.server --host 127.0.0.1 --port 8080 --ai-backend openai
