#!/usr/bin/env bash
set -euo pipefail

echo ">> Gtipal: backend bagimliliklari kuruluyor..."
cd backend
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
deactivate
cd ..

if [ ! -f .env ]; then
  cp .env.example .env
  echo ">> .env.example -> .env kopyalandi. ANTHROPIC_API_KEY ve EXCHANGE_RATE_API_KEY degerlerini doldur."
fi

echo ">> Kurulum tamam. Calistirmak icin: bash run.sh"
