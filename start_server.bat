@echo off
chcp 65001
cd /d "e:\solo\项目\lym-00007"
echo Starting WebAssembly Parser API Server on port 8007...
echo.

REM Try to find and use the correct Python
set PYTHON_CMD=python

REM Check common locations
if exist "C:\Users\Huwenjie\miniconda3\envs\TraeAI-2\python.exe" (
    set "PYTHON_CMD=C:\Users\Huwenjie\miniconda3\envs\TraeAI-2\python.exe"
    goto :found
)

if exist "C:\Users\Huwenjie\anaconda3\envs\TraeAI-2\python.exe" (
    set "PYTHON_CMD=C:\Users\Huwenjie\anaconda3\envs\TraeAI-2\python.exe"
    goto :found
)

:found
echo Using Python: %PYTHON_CMD%
echo.

REM Install flask if not installed
%PYTHON_CMD% -m pip install flask --quiet

REM Start server
%PYTHON_CMD% server.py

pause
