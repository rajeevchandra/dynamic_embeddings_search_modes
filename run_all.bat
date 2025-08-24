@echo off
setlocal
start "API :8000" cmd /k call run_api.bat
start "UI  :8501" cmd /k call run_ui.bat
start "WATCHER"   cmd /k call run_watcher.bat
endlocal
