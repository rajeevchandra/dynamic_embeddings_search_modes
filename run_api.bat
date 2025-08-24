@echo off
setlocal
call venv\Scripts\activate
uvicorn backend.app.main:app --host localhost --port 8000 --reload
endlocal
