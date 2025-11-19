@echo off

REM RAG Docs Setup Script for Windows

echo =========================================
echo RAG Docs - Setup Script
echo =========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo X Python is not installed. Please install Python 3.8 or higher.
    pause
    exit /b 1
)

echo [OK] Python found
python --version
echo.

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

if errorlevel 1 (
    echo X Failed to create virtual environment
    pause
    exit /b 1
)

echo [OK] Virtual environment created
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1

REM Install requirements
echo Installing dependencies (this may take a few minutes)...
pip install -r requirements.txt

if errorlevel 1 (
    echo X Failed to install dependencies
    pause
    exit /b 1
)

echo [OK] Dependencies installed
echo.

echo =========================================
echo [OK] Setup Complete!
echo =========================================
echo.
echo Next steps:
echo.
echo 1. Activate the virtual environment:
echo    venv\Scripts\activate
echo.
echo 2. Add your first documentation folder:
echo    python cli.py add ^<name^> ^<path^> --index
echo.
echo 3. List your areas:
echo    python cli.py list
echo.
echo 4. Configure MCP in Claude Code:
echo    Edit: %%APPDATA%%\Claude\claude_desktop_config.json
echo    Use the template in: mcp_config_example.json
echo    Replace /absolute/path/to/rag-docs with your project path
echo.
echo For full documentation, see README.md
echo.

pause
