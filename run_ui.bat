@echo off
setlocal
call venv\Scripts\activate
streamlit run frontend\streamlit_app.py --server.port 8501 --server.address localhost
endlocal
