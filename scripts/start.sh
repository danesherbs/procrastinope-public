#!/bin/bash

# Procrastinope startup script
# Usage: ./start.sh [--debug] [--reload]
# OS check (macOS only supported)
UNAME_OUT="$(uname -s)"
if [ "$UNAME_OUT" != "Darwin" ]; then
    echo -e "${RED}WARNING:  ${RESET}This tool is designed for macOS. Your OS is '$UNAME_OUT'. Proceed at your own risk."
fi


# Parse command line arguments
DEBUG=false
RELOAD=false

for arg in "$@"; do
    case $arg in
        --debug)
            DEBUG=true
            ;;
        --reload)
            RELOAD=true
            ;;
    esac
done

# Define colors for logging to match uvicorn style
GREEN='\033[32m'
BLUE='\033[34m'
RED='\033[31m'
RESET='\033[0m'

# Logging functions to match uvicorn style
info() {
    echo -e "${GREEN}INFO:     ${RESET}$1"
}

debug() {
    if [[ "$DEBUG" == true ]]; then
        echo -e "${BLUE}DEBUG:    ${RESET}$1"
    fi
}

error() {
    echo -e "${RED}ERROR:    ${RESET}$1"
}

# Change to project root directory
cd "$(dirname "$0")/.." || exit

# Define ports
API_PORT=8000

# Check if Python environment is active
if [[ -z "${VIRTUAL_ENV}" ]]; then
    debug "No active Python virtual environment detected"
    if [ -d ".venv" ]; then
        debug "Activating project virtual environment..."
        source .venv/bin/activate
    else
        error "No .venv directory found. Please set up the project first:"
        echo "       uv venv && source .venv/bin/activate && uv pip install -e ."
        exit 1
    fi
fi

# Function to check if a process is running on a specific port
function check_port() {
    if command -v nc >/dev/null 2>&1; then
        nc -z localhost $1 2>/dev/null
    else
        lsof -i :$1 > /dev/null 2>&1
    fi
}

# Check if ports are already in use
if check_port $API_PORT; then
    error "Port $API_PORT is already in use. Please stop the process and try again."
    exit 1
fi

# Request sudo access upfront
info "Procrastinope needs administrator privileges to modify your system's hosts file."
info "Please enter your macOS password:"

# Test sudo access and keep it active
if ! sudo -v; then
    error "Administrator privileges are required to run Procrastinope."
    exit 1
fi

# Start API server (sudo session is already active)
# Use the venv's Python to ensure correct environment under sudo, and disable websockets to avoid optional deps.
PYTHON_BIN="$(python -c 'import sys; print(sys.executable)')"
UVICORN_ARGS=("$PYTHON_BIN" -m uvicorn procrastinope.api.app:app --host 0.0.0.0 --port "$API_PORT" --ws none)

if [[ "$DEBUG" == true ]]; then
    UVICORN_ARGS+=(--log-level debug)
    debug "Debug mode enabled"
fi

if [[ "$RELOAD" == true ]]; then
    UVICORN_ARGS+=(--reload)
    info "Auto-reload enabled - server will restart when code changes"
fi

debug "Starting server at http://localhost:$API_PORT..."
sudo "${UVICORN_ARGS[@]}" &
API_PID=$!

# Wait for server to fully start up
debug "Waiting for server to start..."
for i in {1..10}; do
    sleep 1
    if check_port $API_PORT; then
        debug "Server is responding on port $API_PORT"
        break
    fi
    if ! kill -0 $API_PID 2>/dev/null; then
        error "Server process died during startup."
        exit 1
    fi
    if [ $i -eq 10 ]; then
        error "Server failed to start within 10 seconds."
        sudo kill -TERM $API_PID 2>/dev/null
        exit 1
    fi
done

# Print instructions
info "Procrastinope is running!"
info "Web Interface: http://localhost:$API_PORT"
info "API Documentation: http://localhost:$API_PORT/docs"
info "Running in background (PID: $API_PID)."
info "You can shutdown from the UI, or stop manually with: sudo kill -TERM $API_PID"

exit 0
