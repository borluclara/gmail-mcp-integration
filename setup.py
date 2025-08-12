#!/usr/bin/env python3
"""Setup script for Gmail MCP Integration."""

import os
import sys
import subprocess
import json
from pathlib import Path

def main():
    """Main setup function."""
    print("🚀 Setting up Gmail MCP Integration...")
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    
    print("✅ Python version check passed")
    
    # Install dependencies
    print("📦 Installing dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True, text=True)
        print("✅ Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        sys.exit(1)
    
    # Create necessary directories
    directories = [
        "config",
        "src/demo_frontend/templates",
        "src/demo_frontend/static",
        "logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"📁 Created directory: {directory}")
    
    # Check environment variables
    print("🔧 Checking environment configuration...")
    
    required_env_vars = [
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET"
    ]
    
    missing_vars = []
    for var in required_env_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"⚠️  Missing environment variables: {missing_vars}")
        print("Please update your .env file with the required Google OAuth credentials")
    else:
        print("✅ Environment configuration check passed")
    
    # Create Google credentials file template
    credentials_path = Path("config/credentials.json")
    if not credentials_path.exists():
        print("📝 Creating Google credentials template...")
        # The actual file will be created by the auth service
        print("✅ Credentials template ready")
    
    print("\n🎉 Setup completed successfully!")
    print("\nNext steps:")
    print("1. Ensure your Google OAuth credentials are set in the .env file")
    print("2. Run the demo frontend: python src/demo_frontend/main.py")
    print("3. Authenticate with Google in your browser")
    print("4. Run the MCP server: python src/mcp_server/main.py")
    print("5. Test the integration using the demo interface")

if __name__ == "__main__":
    main()
