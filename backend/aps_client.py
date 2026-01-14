#!/usr/bin/env python3
"""
APS API Client for Hub Project Picker

Handles communication with APS Data Management and HQ APIs
"""

import json
from typing import Dict, List, Any, Optional

import requests

from auth import AuthManager, AuthError


class APSError(Exception):
    """Custom exception for APS API errors"""
    pass


class APSClient:
    """Client for APS Data Management and HQ APIs"""
    
    def __init__(self):
        self.auth_manager = AuthManager()
        self.session = requests.Session()
        self.session.timeout = 30
    
    def _make_authenticated_request(self, url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Make authenticated API request with access token"""
        try:
            access_token = self.auth_manager.get_access_token()
        except AuthError as e:
            raise APSError(f"Authentication failed: {e}")
        
        request_headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        if headers:
            request_headers.update(headers)
        
        try:
            response = self.session.get(url, headers=request_headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                status_code = e.response.status_code
                
                # Try to get response body for error details
                try:
                    response_body = e.response.json()
                except:
                    response_body = e.response.text
                
                # Create structured error with upstream details
                error_details = {
                    "message": "API request failed",
                    "upstream": {
                        "status": status_code,
                        "url": url,
                        "body": response_body
                    }
                }
                
                if status_code == 401:
                    error_details["message"] = "Authentication failed: Token expired or invalid"
                    error_details["next_steps"] = "Re-run 3-leg bootstrap to regenerate token file"
                elif status_code == 403:
                    if isinstance(response_body, dict):
                        error_msg = response_body.get("message", "Access forbidden")
                        error_code = response_body.get("code", "")
                        
                        if error_code == 1003:
                            error_details["message"] = f"API endpoint requires 2-leg authentication but 3-leg token was used: {error_msg}"
                            error_details["next_steps"] = "Use Data Management API endpoints that support 3-leg auth"
                        else:
                            error_details["message"] = f"Access forbidden: {error_msg}"
                            error_details["next_steps"] = "Verify app permissions and user access"
                    else:
                        error_details["message"] = f"Access forbidden: {e.response.reason}"
                        error_details["next_steps"] = "Verify app permissions and user access"
                elif status_code == 404:
                    error_details["message"] = "Resource not found"
                    error_details["next_steps"] = "Verify account/project IDs and region settings"
                else:
                    if isinstance(response_body, dict):
                        error_msg = response_body.get("message", str(e))
                    else:
                        error_msg = str(e)
                    error_details["message"] = f"API request failed: {error_msg}"
                
                # Raise APSError with structured details that can be caught by Flask
                raise APSError(json.dumps(error_details))
            else:
                raise APSError(
                    f"Network error: {e}\n"
                    f"Check your internet connection and try again"
                )
    
    def get_hubs(self) -> List[Dict[str, Any]]:
        """Get list of hubs accessible to the user"""
        hubs_url = "https://developer.api.autodesk.com/project/v1/hubs"
        
        response_data = self._make_authenticated_request(hubs_url)
        
        hubs = []
        for hub_data in response_data.get("data", []):
            hub_id = hub_data["id"]
            hub_name = hub_data["attributes"]["name"]
            
            # Derive account ID by removing 'b.' prefix from hub ID
            if hub_id.startswith("b."):
                acc_account_id = hub_id[2:]  # Remove 'b.' prefix
            else:
                acc_account_id = hub_id  # Use as-is if no prefix
            
            hub = {
                "id": hub_id,
                "name": hub_name,
                "acc_hub_id": hub_id,  # Keep original with 'b.' prefix
                "acc_account_id": acc_account_id  # Without 'b.' prefix for HQ API
            }
            hubs.append(hub)
        
        if not hubs:
            raise APSError(
                "No hubs found for this user\n"
                "Next steps: Verify user has access to ACC projects or check region settings"
            )
        
        return hubs
    
    def get_projects(self, hub_id_or_account_id: str) -> List[Dict[str, Any]]:
        """Get list of projects for a specific hub via Data Management API (3-leg compatible)
        
        Args:
            hub_id_or_account_id: Hub ID (with or without "b." prefix) or account ID
        """
        # Ensure hub_id has "b." prefix for Data Management API
        if not hub_id_or_account_id.startswith("b."):
            hub_id = f"b.{hub_id_or_account_id}"
        else:
            hub_id = hub_id_or_account_id
        
        # Use Data Management API endpoint which supports 3-leg authentication
        projects_url = f"https://developer.api.autodesk.com/project/v1/hubs/{hub_id}/projects"
        
        response_data = self._make_authenticated_request(projects_url)
        
        projects = []
        for project_data in response_data.get("data", []):
            # Extract project ID and name from Data Management API response format
            dm_project_id = project_data["id"]  # This includes "b." prefix
            project_name = project_data["attributes"]["name"]
            
            # Extract ACC project ID from extension data if available
            acc_project_id = None
            extension_data = project_data.get("attributes", {}).get("extension", {}).get("data", {})
            if extension_data and "projectId" in extension_data:
                acc_project_id = extension_data["projectId"]
            else:
                # Fallback: remove "b." prefix from DM project ID
                if dm_project_id.startswith("b."):
                    acc_project_id = dm_project_id[2:]
                else:
                    acc_project_id = dm_project_id
            
            project = {
                "name": project_name,
                "acc_project_id": acc_project_id,  # ACC UUID for ACC APIs
                "dm_project_id": dm_project_id,    # DM ID with "b." prefix
                "dm_hub_id": hub_id  # Hub ID with "b." prefix
            }
            projects.append(project)
        
        return projects
    
    def validate_connection(self) -> dict:
        """Validate API connection and return status"""
        try:
            hubs = self.get_hubs()
            return {
                "status": "success",
                "message": f"Connected successfully. Found {len(hubs)} hub(s).",
                "hub_count": len(hubs)
            }
        except APSError as e:
            return {
                "status": "error",
                "message": str(e),
                "hub_count": 0
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Unexpected error: {e}",
                "hub_count": 0
            }
