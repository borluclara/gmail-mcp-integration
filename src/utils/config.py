"""Configuration management for Gmail MCP integration."""

import os
from typing import Dict, Optional
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

def load_config() -> Dict[str, str]:
    """Load configuration from environment variables."""
    # Load .env file
    load_dotenv()
    
    config = {
        # Google OAuth
        'GOOGLE_CLIENT_ID': os.getenv('GOOGLE_CLIENT_ID', ''),
        'GOOGLE_CLIENT_SECRET': os.getenv('GOOGLE_CLIENT_SECRET', ''),
        'GOOGLE_REDIRECT_URI': os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:8000/auth/callback'),
        
        # MCP Server
        'MCP_SERVER_HOST': os.getenv('MCP_SERVER_HOST', 'localhost'),
        'MCP_SERVER_PORT': os.getenv('MCP_SERVER_PORT', '8080'),
        
        # Demo Frontend
        'DEMO_HOST': os.getenv('DEMO_HOST', 'localhost'),
        'DEMO_PORT': os.getenv('DEMO_PORT', '8000'),
        
        # Application
        'APP_NAME': os.getenv('APP_NAME', 'Gmail MCP Integration'),
        'DEBUG': os.getenv('DEBUG', 'False').lower() == 'true',
        'LOG_LEVEL': os.getenv('LOG_LEVEL', 'INFO'),
        
        # Anthropic API (for AI features)
        'ANTHROPIC_API_KEY': os.getenv('ANTHROPIC_API_KEY', ''),
    }
    
    # Validate required configuration
    required_fields = ['GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET']
    missing_fields = [field for field in required_fields if not config[field]]
    
    if missing_fields:
        logger.warning(f"Missing required configuration fields: {missing_fields}")
    
    return config

def get_google_credentials_config() -> Dict[str, str]:
    """Get Google credentials configuration for OAuth flow."""
    config = load_config()
    
    return {
        "web": {
            "client_id": config['GOOGLE_CLIENT_ID'],
            "client_secret": config['GOOGLE_CLIENT_SECRET'],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [config['GOOGLE_REDIRECT_URI']],
        }
    }

def get_scopes() -> list:
    """Get required OAuth scopes."""
    return [
        'openid',
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile',
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.modify',
        'https://www.googleapis.com/auth/calendar',
        'https://www.googleapis.com/auth/calendar.events'
    ]

def get_app_config() -> Dict[str, any]:
    """Get application configuration."""
    config = load_config()
    
    return {
        'host': config['DEMO_HOST'],
        'port': int(config['DEMO_PORT']),
        'debug': config['DEBUG'],
        'app_name': config['APP_NAME'],
        'log_level': config['LOG_LEVEL']
    }

def get_mcp_server_config() -> Dict[str, any]:
    """Get MCP server configuration."""
    config = load_config()
    
    return {
        'host': config['MCP_SERVER_HOST'],
        'port': int(config['MCP_SERVER_PORT'])
    }
