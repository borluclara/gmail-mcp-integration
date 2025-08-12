# PowerShell script to start the new MCP server
Write-Host "Starting Gmail MCP Server with proper protocol implementation..." -ForegroundColor Green

# Change to the script directory
Set-Location -Path $PSScriptRoot

# Set Python path to include src directory
$env:PYTHONPATH = "$PSScriptRoot\src;$env:PYTHONPATH"

# Run the new MCP server
Write-Host "Starting MCP server..." -ForegroundColor Yellow
& "$PSScriptRoot\myenv\Scripts\python.exe" "$PSScriptRoot\src\mcp_server\mcp_server.py"

Write-Host "Press any key to continue..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
