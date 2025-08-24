@echo off
setlocal

IF NOT EXIST .venv (
  echo [setup] Creating virtualenv...
  python -m venv .venv
) ELSE (
  echo [setup] Virtualenv already exists.
)

echo [setup] Activating venv and installing requirements...
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

if not exist .env (
  echo [setup] Creating .env from .env.example...
  copy /Y .env.example .env >nul
)

echo.
echo [setup] OPTIONAL (Ollama on Windows):
echo   1) Install Ollama: https://ollama.com/download
echo   2) In a separate terminal:  ollama pull nomic-embed-text  &&  ollama pull llama3.1
echo.
echo [setup] Done.
endlocal
