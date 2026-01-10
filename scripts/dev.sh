#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

backend_dir="$root_dir/backend"
frontend_dir="$root_dir/frontend"

kill_port() {
  local port="$1"
  local pids
  pids="$(lsof -ti tcp:"$port" || true)"
  if [ -n "$pids" ]; then
    kill -9 $pids
  fi
}

if [ ! -d "$backend_dir/.venv" ]; then
  python -m venv "$backend_dir/.venv"
fi

source "$backend_dir/.venv/bin/activate"

export PYTHONPATH="$backend_dir/src:$root_dir/src"

pip install -e "$backend_dir" >/dev/null

kill_port 8000
kill_port 5173

uvicorn app.main:app --reload --port 8000 --host 0.0.0.0 --app-dir "$backend_dir" &
backend_pid=$!

cd "$frontend_dir"
if [ ! -d node_modules ]; then
  npm install
fi

npm run dev -- --host 0.0.0.0 --port 5173 &
frontend_pid=$!

trap 'kill $backend_pid $frontend_pid' EXIT

wait $backend_pid $frontend_pid
