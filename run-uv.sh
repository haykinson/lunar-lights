#!/bin/bash
# Run Lunar Lights using UV with Python 3.9
# For manual testing before installing as a service

cd "$(dirname "$0")"

if ! command -v uv &> /dev/null; then
    echo "Error: UV is not installed"
    echo "Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "Starting Lunar Lights with UV (Python 3.9)..."
source .venv/bin/activate
uv run --python 3.9 python3 main.py
