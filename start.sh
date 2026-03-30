#!/bin/bash
# start.sh — Starts the MCP Toolbox server and then the FastAPI app

set -e

# 1. Start the MCP Toolbox server in the background
echo "==> Starting MCP Toolbox server on port 5000..."
./toolbox --tools-file tools.yaml --port 5000 &
TOOLBOX_PID=$!

# Wait for the Toolbox server to be ready (check /api/toolsets endpoint)
echo "==> Waiting for Toolbox server..."
for i in $(seq 1 30); do
    if curl -sf http://127.0.0.1:5000/api/toolsets > /dev/null 2>&1; then
        echo "==> Toolbox server is ready!"
        break
    fi
    if [ "$i" -eq 30 ]; then
        echo "==> WARNING: Toolbox may not be fully ready, starting app anyway..."
    fi
    sleep 1
done

# 2. Set the Toolbox URL for the agent
export TOOLBOX_URL="http://127.0.0.1:5000"

# 3. Start the FastAPI app
echo "==> Starting FastAPI app on port ${PORT:-8080}..."
exec python main.py
