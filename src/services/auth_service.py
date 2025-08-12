"""Authentication service for Google OAuth 2.0."""

import json
import os
from typing import Dict, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import logging
from utils.config import get_google_credentials_config, get_scopes

# Allow insecure transport for development (localhost)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, credentials_path: str = "config/credentials.json", token_path: str = "config/token.json"):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.scopes = get_scopes()
        self._credentials: Optional[Credentials] = None
        
        # Create credentials file if it doesn't exist
        self._ensure_credentials_file()
    
    def get_credentials(self) -> Optional[Credentials]:
        """Get valid credentials, refreshing if necessary."""
        if self._credentials and self._credentials.valid:
            return self._credentials
        
        # Load from token file if exists
        if os.path.exists(self.token_path):
            try:
                self._credentials = Credentials.from_authorized_user_file(self.token_path, self.scopes)
                logger.info(f"Loaded credentials from token file: {self.token_path}")
            except Exception as e:
                logger.error(f"Failed to load credentials from token file: {e}")
                self._credentials = None
                
        # Try to find token in alternative locations if not found
        if not self._credentials:
            # Check demo frontend location
            demo_token_path = os.path.join(os.path.dirname(__file__), "..", "demo_frontend", "config", "token.json")
            if os.path.exists(demo_token_path):
                try:
                    self._credentials = Credentials.from_authorized_user_file(demo_token_path, self.scopes)
                    logger.info(f"Loaded credentials from demo frontend token file: {demo_token_path}")
                    # Save to our expected location for future use
                    self._save_credentials()
                except Exception as e:
                    logger.error(f"Failed to load credentials from demo frontend token file: {e}")
                    
            # Check root project location
            if not self._credentials:
                root_token_path = os.path.join(os.path.dirname(__file__), "..", "..", "config", "token.json")
                if os.path.exists(root_token_path):
                    try:
                        self._credentials = Credentials.from_authorized_user_file(root_token_path, self.scopes)
                        logger.info(f"Loaded credentials from root token file: {root_token_path}")
                        # Save to our expected location for future use
                        self._save_credentials()
                    except Exception as e:
                        logger.error(f"Failed to load credentials from root token file: {e}")
        
        # Refresh if expired
        if self._credentials and self._credentials.expired and self._credentials.refresh_token:
            try:
                self._credentials.refresh(Request())
                self._save_credentials()
                logger.info("Refreshed expired credentials")
            except Exception as e:
                logger.error(f"Failed to refresh credentials: {e}")
                self._credentials = None
        
        return self._credentials
    
    def initiate_oauth_flow(self, redirect_uri: str) -> tuple[str, Flow]:
        """Initiate OAuth flow and return authorization URL and flow object."""
        if not os.path.exists(self.credentials_path):
            raise FileNotFoundError(f"Credentials file not found: {self.credentials_path}")
        
        # Clear any existing token file to start fresh
        if os.path.exists(self.token_path):
            os.remove(self.token_path)
            logger.info("Cleared existing token file for fresh OAuth flow")
        
        flow = Flow.from_client_secrets_file(
            self.credentials_path,
            scopes=self.scopes,
            redirect_uri=redirect_uri
        )
        
        authorization_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        
        return authorization_url, flow
    
    def complete_oauth_flow(self, flow: Flow, authorization_response: str) -> Credentials:
        """Complete OAuth flow with authorization response."""
        try:
            # Clear any existing token file to avoid scope mismatch
            if os.path.exists(self.token_path):
                os.remove(self.token_path)
                logger.info("Cleared existing token file")
            
            flow.fetch_token(authorization_response=authorization_response)
            self._credentials = flow.credentials
            self._save_credentials()
            logger.info("OAuth flow completed successfully")
            return self._credentials
        except Exception as e:
            logger.error(f"Failed to complete OAuth flow: {e}")
            raise
    
    def _save_credentials(self):
        """Save credentials to token file."""
        if self._credentials:
            try:
                os.makedirs(os.path.dirname(self.token_path), exist_ok=True)
                with open(self.token_path, 'w') as token_file:
                    token_file.write(self._credentials.to_json())
                logger.info("Credentials saved to token file")
            except Exception as e:
                logger.error(f"Failed to save credentials: {e}")
    
    def is_authenticated(self) -> bool:
        """Check if user is authenticated."""
        creds = self.get_credentials()
        return creds is not None and creds.valid
    
    def revoke_credentials(self):
        """Revoke and clear credentials."""
        try:
            if self._credentials:
                self._credentials.revoke(Request())
            if os.path.exists(self.token_path):
                os.remove(self.token_path)
            self._credentials = None
            logger.info("Credentials revoked and cleared")
        except Exception as e:
            logger.error(f"Failed to revoke credentials: {e}")
    
    def get_user_info(self) -> Dict:
        """Get authenticated user information."""
        creds = self.get_credentials()
        if not creds:
            raise Exception("Not authenticated")
        
        try:
            service = build('oauth2', 'v2', credentials=creds)
            user_info = service.userinfo().get().execute()
            return user_info
        except Exception as e:
            logger.error(f"Failed to get user info: {e}")
            raise
    
    def _ensure_credentials_file(self):
        """Ensure credentials file exists with proper configuration."""
        if not os.path.exists(self.credentials_path):
            os.makedirs(os.path.dirname(self.credentials_path), exist_ok=True)
            
            # Create credentials file from environment variables
            credentials_config = get_google_credentials_config()
            
            with open(self.credentials_path, 'w') as f:
                json.dump(credentials_config, f, indent=2)
            
            logger.info(f"Created credentials file: {self.credentials_path}")