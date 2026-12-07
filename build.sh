#!/usr/bin/env bash
# Exit on error
set -o errexit

echo "==> Upgrading pip..."
pip install --upgrade pip

echo "==> Installing Python dependencies..."
pip install --no-cache-dir -r requirements-render.txt

echo "==> Downloading spaCy language model (en_core_web_sm)..."
python -m spacy download en_core_web_sm || echo "Warning: spaCy download failed; falling back to rule-based NLP."

echo "==> Building React frontend..."
cd frontend
npm ci --no-audit --no-fund
npm run build
cd ..

echo "==> Creating runtime directories..."
mkdir -p data/uploads data/cvs data/temp logs

echo "==> Build completed successfully."
