#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "Starting app with heuristic AI backend on http://127.0.0.1:8080"
PYTHONPATH=src python3 -m certo_engine.server --host 127.0.0.1 --port 8080 --ai-backend heuristic
