#!/usr/bin/env bash
# Start the website: ./run.sh  (--open to launch the browser, --port to change the port)
set -euo pipefail
cd "$(dirname "$0")"
exec python3 server.py "$@"
