@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
pip show argon2-cffi > install_check.txt 2>&1
type install_check.txt
