#!/bin/bash
set -e

if ! command -v uv &> /dev/null; then
    echo "uv is not installed. Please install it first."
    echo "You can install it with: pip install uv"
    exit 1
fi

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    uv venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing dependencies..."
uv pip install -e ".[dev]"

echo "Setting up pre-commit hooks..."
pre-commit install

echo "Setup complete!"
