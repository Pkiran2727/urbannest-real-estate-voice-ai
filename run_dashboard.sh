#!/bin/bash
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"
PYTHON=".venv/bin/python"
if [ ! -f "$PYTHON" ]; then
    PYTHON="python3"
fi
export CUDA_VISIBLE_DEVICES=""
echo "Starting UrbanNest Streamlit Operations Dashboard on http://127.0.0.1:8501 (CPU Only)..."
$PYTHON -m streamlit run app/dashboard.py --server.port 8501 --server.address 127.0.0.1

