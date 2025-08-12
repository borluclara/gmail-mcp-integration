"""
Start script for Gmail MCP Integration.
Launches both the demo frontend and MCP server.
"""

import os
import sys
import subprocess
import time
import shutil
from pathlib import Path

# Project root directory
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

def copy_config_files():
    """Copy necessary config files between directories."""
    print("Copying configuration files...")
    
    # Create config directories if they don't exist
    frontend_config_dir = os.path.join(ROOT_DIR, "src", "demo_frontend", "config")
    mcp_config_dir = os.path.join(ROOT_DIR, "src", "mcp_server", "config")
    
    os.makedirs(frontend_config_dir, exist_ok=True)
    os.makedirs(mcp_config_dir, exist_ok=True)
    
    # Copy .env file to both directories
    env_file = os.path.join(ROOT_DIR, ".env")
    if os.path.exists(env_file):
        shutil.copy(env_file, os.path.join(ROOT_DIR, "src", "demo_frontend", ".env"))
        shutil.copy(env_file, os.path.join(ROOT_DIR, "src", "mcp_server", ".env"))
    
    # Copy credentials file if it exists
    creds_file = os.path.join(frontend_config_dir, "credentials.json")
    if os.path.exists(creds_file):
        shutil.copy(creds_file, os.path.join(mcp_config_dir, "credentials.json"))
    
    # Copy token file if it exists
    token_file = os.path.join(frontend_config_dir, "token.json")
    if os.path.exists(token_file):
        shutil.copy(token_file, os.path.join(mcp_config_dir, "token.json"))

def start_frontend():
    """Start the demo frontend server."""
    print("Starting Demo Frontend...")
    frontend_dir = os.path.join(ROOT_DIR, "src", "demo_frontend")
    
    # Change to frontend directory
    os.chdir(frontend_dir)
    
    # Start frontend process
    frontend_process = subprocess.Popen(
        [sys.executable, "main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait a moment to make sure it starts
    time.sleep(2)
    
    if frontend_process.poll() is not None:
        print("ERROR: Demo Frontend failed to start!")
        stdout, stderr = frontend_process.communicate()
        print(f"STDOUT: {stdout}")
        print(f"STDERR: {stderr}")
        sys.exit(1)
    
    print(f"Demo Frontend started at http://localhost:8000")
    return frontend_process

def start_mcp_server():
    """Start the MCP server."""
    print("Starting MCP Server...")
    mcp_dir = os.path.join(ROOT_DIR, "src", "mcp_server")
    
    # Change to MCP directory
    os.chdir(mcp_dir)
    
    # Start MCP server process
    mcp_process = subprocess.Popen(
        [sys.executable, "main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait a moment to make sure it starts
    time.sleep(2)
    
    if mcp_process.poll() is not None:
        print("ERROR: MCP Server failed to start!")
        stdout, stderr = mcp_process.communicate()
        print(f"STDOUT: {stdout}")
        print(f"STDERR: {stderr}")
        sys.exit(1)
    
    print(f"MCP Server started at http://localhost:8080")
    return mcp_process

def print_instructions():
    """Print usage instructions."""
    print("\n" + "="*60)
    print(" Gmail MCP Integration - Running")
    print("="*60)
    print("\n1. Open your browser and navigate to: http://localhost:8000")
    print("2. Login with your Google account if prompted")
    print("3. Test the features in the web interface")
    print("\nPress Ctrl+C to stop all servers\n")
    print("="*60 + "\n")

def main():
    """Main entry point."""
    try:
        # Copy config files between directories
        copy_config_files()
        
        # Start both servers
        frontend_process = start_frontend()
        mcp_process = start_mcp_server()
        
        # Print instructions
        print_instructions()
        
        # Keep the script running
        while True:
            # Check if processes are still running
            if frontend_process.poll() is not None:
                print("Frontend process exited unexpectedly")
                break
            if mcp_process.poll() is not None:
                print("MCP Server process exited unexpectedly")
                break
            
            # Sleep to reduce CPU usage
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down servers...")
    finally:
        # Ensure processes are terminated
        try:
            if 'frontend_process' in locals():
                frontend_process.terminate()
                frontend_process.wait(timeout=5)
        except:
            pass
        
        try:
            if 'mcp_process' in locals():
                mcp_process.terminate()
                mcp_process.wait(timeout=5)
        except:
            pass
        
        print("All servers stopped. Goodbye!")

if __name__ == "__main__":
    main()
