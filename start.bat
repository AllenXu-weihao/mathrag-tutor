@echo off
echo ================================
echo   大学数学智能辅导 v1.0
echo ================================
echo.
call .\venv\Scripts\activate.bat
echo [OK] 虚拟环境已激活
echo.
echo 正在启动 Streamlit...
start http://localhost:8501
streamlit run main.py
pause
