@echo off
echo Starting Gmail MCP Server with proper protocol implementation...

REM Activate virtual environment
call myenv\Scripts\activate

REM Change to the correct directory
cd /d "%~dp0"

REM Set Python path to include src directory
set PYTHONPATH=%CD%\src;%PYTHONPATH%

REM Run the new MCP server
python src\mcp_server\mcp_server.py

pause
