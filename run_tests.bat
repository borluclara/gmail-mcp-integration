@echo off
echo Running Gmail MCP Integration Test Suite...
echo.

REM Activate virtual environment
call myenv\Scripts\activate

REM Set Python path
set PYTHONPATH=%CD%\src;%PYTHONPATH%

REM Run tests based on argument
if "%1"=="tools" (
    echo Running MCP Tools Tests...
    python tests\run_tests.py tools
) else if "%1"=="integration" (
    echo Running Integration Tests...
    python tests\run_tests.py integration
) else if "%1"=="all" (
    echo Running All Tests...
    python tests\run_tests.py all
) else (
    echo Usage: run_tests.bat [all^|tools^|integration]
    echo.
    echo Options:
    echo   all          - Run all tests
    echo   tools        - Run MCP tools tests only
    echo   integration  - Run integration tests only
    echo.
    echo Example: run_tests.bat tools
)

echo.
echo Tests completed.
pause
