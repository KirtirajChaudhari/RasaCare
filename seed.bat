@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python backend\seed_diet_test.py > seed_log.txt 2>&1
type seed_log.txt
