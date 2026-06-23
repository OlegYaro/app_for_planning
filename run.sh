#!/bin/bash
# Launch the Eisenhower planner (macOS / Linux).
# Run once first:  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd "$(dirname "$0")" || exit 1

if [ -x ".venv/bin/python" ]; then
    exec .venv/bin/python main.py
else
    exec python3 main.py
fi
