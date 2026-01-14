#!/usr/bin/env python3
"""
Authentication module for Hub Project Picker

Handles 3-leg OAuth authentication with fallback file locations:
1. Primary: C:/Dev/MCP2/env/aps_3leg.env and C:/Dev/MCP2/outputs/aps_3leg.refresh_token.json
2. Fallback: C:/Dev/MCP2/scripts/reusable/project_selector/env/aps_3leg.env and outputs/aps_3leg.refresh_token.json
"""

import json
import os
import sys
from pathlib import Path
from typing import Optional, Tuple

import requests
from dotenv import load_dotenv

# Explicitly load shared access token provider without module name collision
import importlib.util

scripts_path = Path(__file__).resolve().parents[3] / "scripts"
provider_path = scripts_path / "auth" / "access_token_provider.py"

if not provider_path.exists():
    raise ImportError(f"access_token_provider.py not found at {provider_path}")

spec = importlib.util.spec_from_file_location(
    "mcp2_access_token_provider",
    str(provider_path)
)
if spec is None or spec.loader is None:
    raise ImportError(f"Failed to load access_token_provider from {provider_path}")

_provider = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_provider)

get_shared_access_token = _provider.get_access_token
AccessTokenError = _provider.AccessTokenError


class AuthError(Exception):
    """Custom exception for authentication errors"""
    pass


class AuthManager:
    """Manages 3-leg OAuth authentication with hierarchical file locations"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = 30
        
        # Use ONLY canonical locations (no fallback)
        self.canonical_env_path = Path("C:/Dev/MCP2/env/aps_3leg.env")
        self.canonical_token_path = Path("C:/Dev/MCP2/outputs/aps_3leg.refresh_token.json")
        
        # Load environment variables
        self.client_id, self.client_secret = self._load_credentials()
    
    def _check_canonical_file(self, canonical_path: Path, file_type: str) -> Path:
        """Check canonical file exists, fail fast if not found"""
        if canonical_path.exists():
            return canonical_path
        
        raise AuthError(
            f"Canonical {file_type} file not found: {canonical_path}\n"
            f"Expected canonical location only (no fallback)\n"
            f"Run: python C:/Dev/MCP2/scripts/bootstrap_aps_3leg.py"
        )
    
    def _load_credentials(self) -> Tuple[str, str]:
        """Load APS credentials from canonical environment file only"""
        env_file = self._check_canonical_file(self.canonical_env_path, "environment")
        
        # Load environment variables from the found file
        load_dotenv(env_file, override=True)
        
        client_id = os.getenv("APS_CLIENT_ID")
        client_secret = os.getenv("APS_CLIENT_SECRET")
        
        if not client_id:
            raise AuthError(
                f"APS_CLIENT_ID not found in {env_file}\n"
                f"Expected format: APS_CLIENT_ID=your_client_id"
            )
        
        if not client_secret:
            raise AuthError(
                f"APS_CLIENT_SECRET not found in {env_file}\n"
                f"Expected format: APS_CLIENT_SECRET=your_client_secret"
            )
        
        return client_id, client_secret
    
    # Refresh token loading removed - hub_project_picker is now refresh-token read-only
    # All token operations go through shared access_token_provider
    
    def get_access_token(self) -> str:
        """Get access token via shared provider (never calls token endpoint directly)"""
        print("Hub project picker: Using shared access token provider (no direct token endpoint calls)")
        
        try:
            token_data = get_shared_access_token()
            return token_data["access_token"]
        except AccessTokenError as e:
            raise AuthError(f"Access token provider failed: {e}")
        except Exception as e:
            raise AuthError(f"Unexpected error from access token provider: {e}")
    
    def validate_authentication(self) -> dict:
        """Validate authentication and return status info"""
        try:
            access_token = self.get_access_token()
            return {
                "status": "success",
                "message": "Authentication successful",
                "has_token": True
            }
        except AuthError as e:
            return {
                "status": "error",
                "message": str(e),
                "has_token": False
            }
