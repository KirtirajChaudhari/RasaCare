@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
pip install argon2-cffi -v > install_log.txt 2>&1
type install_log.txt
