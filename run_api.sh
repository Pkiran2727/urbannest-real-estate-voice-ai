#!/bin/bash
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"
PYTHON=".venv/bin/python"
if [ ! -f "$PYTHON" ]; then
    PYTHON="python3"
fi
PORT="${PORT:-8005}"
export CUDA_VISIBLE_DEVICES=""
echo "Starting UrbanNest FastAPI Backend on http://127.0.0.1:$PORT (CPU Only)..."
$PYTHON -m uvicorn app.api:app --host 127.0.0.1 --port "$PORT" --reload

