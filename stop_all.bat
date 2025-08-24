@echo off
echo Killing common dev processes (safe to ignore 'no instance' messages)...
for %%P in (uvicorn.exe python.exe streamlit.exe) do (
  taskkill /F /IM %%P >nul 2>&1
)
echo Done.
