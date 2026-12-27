#!/usr/bin/env bash
# Start the Go backend, which also serves the website: ./run.sh  (--open to launch the browser)
set -euo pipefail
cd "$(dirname "$0")/backend"   # data paths in the backend are relative to backend/
if [[ "${1:-}" == "--open" ]]; then
  (sleep 2 && xdg-open http://127.0.0.1:8080 >/dev/null 2>&1) &
fi
exec go run .
