@echo off
cd /d "%~dp0"
echo Starting verification... > verify_output.txt
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
) else (
    echo Venv activate script not found >> verify_output.txt
    exit /b 1
)

python "backend\scripts\verify_diet_flow.py" >> verify_output.txt 2>&1
if %errorlevel% neq 0 (
    echo Python script failed with exit code %errorlevel% >> verify_output.txt
) else (
    echo Python script finished successfully >> verify_output.txt
)
type verify_output.txt
