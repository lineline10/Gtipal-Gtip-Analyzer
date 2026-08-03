#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo ">> Backend baslatiliyor (port 8000)..."
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

echo ">> Frontend baslatiliyor (port 5173)..."
cd frontend
python3 -m http.server 5173 &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT

echo ""
echo "Gtipal calisiyor:"
echo "  API:  http://localhost:8000  (docs: /docs)"
echo "  Web:  http://localhost:5173"
echo ""
echo "Codespaces kullaniyorsan 'Ports' sekmesinden 5173 ve 8000 portlarini ac."
echo "Durdurmak icin Ctrl+C."

wait
