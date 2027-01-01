#!/usr/bin/env bash
# Start the Go backend and the Vite frontend: ./run.sh  (--open to launch the browser)
# Ctrl+C stops both, and if one of them exits, the other is stopped too.
set -euo pipefail
cd "$(dirname "$0")"

vite_args=()
if [[ "${1:-}" == "--open" ]]; then
  vite_args+=(--open)
fi

if [[ ! -d frontend/node_modules ]]; then
  (cd frontend && npm ci)
fi

# kill 0 signals the whole process group, so it also reaches the processes
# started by "go run" and "npm run"
trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT

(cd backend && exec go run .) &   # data paths in the backend are relative to backend/
(cd frontend && exec npm run dev -- "${vite_args[@]}") &

wait -n
