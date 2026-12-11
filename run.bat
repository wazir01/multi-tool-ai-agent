@echo off
REM One-click launcher. Double-click to start the agent.
cd /d "%~dp0"
echo ============================================================
echo   Multi-Tool Agent  -  starting server...
echo   Make sure the Ollama app is running.
echo.
echo   Open:  http://localhost:8001
echo   (Keep this window open. Press Ctrl+C to stop.)
echo ============================================================
echo.
start "" http://localhost:8001
".venv\Scripts\python.exe" -m uvicorn api:app --host 127.0.0.1 --port 8001
pause
