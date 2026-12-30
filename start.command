#!/bin/zsh -l
# Double-click to run Downly on this Mac. Close the window to stop it.
cd "${0:A:h}" && exec uv run uvicorn app:app --port 8000
