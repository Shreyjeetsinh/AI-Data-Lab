@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
echo Open http://127.0.0.1:8175/ after the server starts
.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8175 --no-access-log --no-proxy-headers
