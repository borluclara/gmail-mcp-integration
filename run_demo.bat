@echo off
echo Starting Gmail MCP Integration Demo...

REM Check if virtual environment exists
if not exist "myenv" (
    echo Creating virtual environment...
    python -m venv myenv
)

REM Activate virtual environment
call myenv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Start the demo frontend
echo Starting demo frontend...
cd src\demo_frontend
python main.py

pause
