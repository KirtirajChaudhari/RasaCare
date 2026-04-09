@echo off
REM Quick Neo4j Setup Script for Windows
REM This script helps set up Neo4j for RasaCare development

echo.
echo ========================================
echo Neo4j Quick Setup
echo ========================================
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo [!] Docker not found. Make sure Docker Desktop is running.
    echo    Download: https://www.docker.com/products/docker-desktop
    goto menu
)

echo [OK] Docker is installed

:menu
echo.
echo Choose setup option:
echo 1. Start Neo4j (Docker)
echo 2. Stop Neo4j
echo 3. Initialize Knowledge Graph
echo 4. View Neo4j Web UI (opens browser)
echo 5. Check Neo4j Status
echo 6. Reset Neo4j (delete all data)
echo 0. Exit
echo.

set /p choice="Enter choice (0-6): "

if "%choice%"=="1" goto start
if "%choice%"=="2" goto stop
if "%choice%"=="3" goto init
if "%choice%"=="4" goto ui
if "%choice%"=="5" goto status
if "%choice%"=="6" goto reset
if "%choice%"=="0" exit /b

echo Invalid choice. Try again.
goto menu

:start
echo.
echo Starting Neo4j container...
docker-compose up -d neo4j
echo.
echo [+] Neo4j is starting. Wait 10-15 seconds for it to fully initialize.
echo [+] Web UI: http://localhost:7474
echo [+] Credentials: neo4j / rasacare
echo.
timeout /t 5 /nobreak
goto menu

:stop
echo.
echo Stopping Neo4j container...
docker-compose down
echo [+] Neo4j stopped.
echo.
goto menu

:init
echo.
echo Initializing Knowledge Graph...
echo.
python backend/scripts/init_kg.py
echo.
if errorlevel 1 (
    echo [!] Initialization failed. Make sure:
    echo    1. Neo4j is running: docker-compose up -d neo4j
    echo    2. Neo4j has fully initialized (wait 10-15 seconds)
    echo    3. Credentials are correct in backend/.env
) else (
    echo [OK] Knowledge Graph initialized successfully!
    echo.
    echo [+] You can now:
    echo    - Test backend: curl http://localhost:8000/api/v1/kg/stats
    echo    - View browser: http://localhost:7474
)
echo.
goto menu

:ui
echo.
echo Opening Neo4j Web UI in browser...
start http://localhost:7474
timeout /t 2 /nobreak
goto menu

:status
echo.
echo Checking Neo4j status...
docker-compose ps neo4j
echo.
if errorlevel 1 (
    echo [!] Docker Compose not initialized. Run "docker-compose up -d neo4j" first.
) else (
    echo [OK] Use "docker-compose logs -f neo4j" to view logs.
)
echo.
goto menu

:reset
echo.
echo WARNING: This will delete all Neo4j data!
set /p confirm="Are you sure? (yes/no): "
if /i "%confirm%"=="yes" (
    echo Resetting Neo4j...
    docker-compose down -v
    echo [+] Data deleted.
    goto start
) else (
    echo Cancelled.
)
echo.
goto menu
