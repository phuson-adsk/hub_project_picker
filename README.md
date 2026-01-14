# Hub Project Picker

A minimal Python Flask web application for explicit ACC Hub and Project selection. This tool provides a human-driven interface for selecting an Autodesk Construction Cloud hub and project, then writes a deterministic contract file for use by downstream automation.

## Overview

This application serves as the explicit "human choice" step in APS/ACC workflows, ensuring that hub and project selections are always made deliberately by a human user rather than being auto-selected by automation.

## Features

- **Explicit Selection**: Never auto-selects hubs or projects, even if only one option exists
- **Authentication Reuse**: Leverages existing 3-leg OAuth artifacts from canonical locations
- **Contract Compliance**: Writes `projects.json` with exact schema compatibility
- **Error Handling**: Clear feedback for authentication, API, and network issues
- **Type-to-Filter**: Hub dropdown supports filtering for easier selection
- **Real-time Validation**: UI updates dynamically based on selections

## Prerequisites

- Python 3.7+ installed
- Valid APS 3-leg OAuth credentials and refresh token
- Network access to APS APIs

## Required Files

The application looks for authentication files in this order:

### Primary Locations (Canonical)
- `C:\Dev\MCP2\env\aps_3leg.env` - APS credentials
- `C:\Dev\MCP2\outputs\aps_3leg.refresh_token.json` - Refresh token

### Fallback Locations
- `C:\Dev\MCP2\scripts\reusable\project_selector\env\aps_3leg.env`
- `C:\Dev\MCP2\scripts\reusable\project_selector\outputs\aps_3leg.refresh_token.json`

### Expected File Formats

**aps_3leg.env:**
```
APS_CLIENT_ID=your_client_id_here
APS_CLIENT_SECRET=your_client_secret_here
APS_REDIRECT_URI=http://localhost:3000/callback
APS_SCOPES= data:read data:write account:read account:write user-profile:read viewables:read
```

**aps_3leg.refresh_token.json:**
```json
{
  "refresh_token": "your_refresh_token_here"
}
```

## Installation

1. **Navigate to the backend directory:**
   ```powershell
   cd "C:\Dev\MCP2\apps\hub_project_picker\backend"
   ```

2. **Install Python dependencies:**
   ```powershell
   python -m pip install -r requirements.txt
   ```

## Usage

### Starting the Application

1. **Start the Flask server:**
   ```powershell
   cd "C:\Dev\MCP2\apps\hub_project_picker\backend"
   python app.py
   ```

2. **Open your web browser and navigate to:**
   ```
   http://localhost:5000
   ```

### Using the Web Interface

1. **System Check**: The application automatically validates authentication and API connectivity on load

2. **Select Hub**: 
   - Use the filter box to search for hubs by name or account ID
   - Select a hub from the dropdown (required even if only one hub exists)

3. **Select Project**:
   - After hub selection, projects will load automatically
   - Select a project from the dropdown (required even if only one project exists)

4. **Confirm Selection**:
   - Review your selection in the summary panel
   - Click "Confirm Selection & Write Contract" to finalize

5. **Contract Generation**:
   - The application writes `C:\Dev\MCP2\outputs\projects.json`
   - Success message displays the contract file path

## Output Contract

The generated `projects.json` file follows this exact schema:

```json
{
  "generated_at": "2025-12-17T20:30:00.000Z",
  "generated_by": {
    "tool": "hub_project_picker",
    "auth_mode": "3leg"
  },
  "grounding": {
    "retrieved_at": "2025-12-17T20:30:00.000Z",
    "sources": [...]
  },
  "hub": {
    "acc_hub_id": "b.09ccd073-9048-4458-9100-69746c90f7b2",
    "acc_account_id": "09ccd073-9048-4458-9100-69746c90f7b2",
    "name": "Hub Name"
  },
  "projects": [
    {
      "name": "Project Name",
      "acc": {
        "project_id": "fb738b81-edf8-456d-be09-25d36fa673c9"
      },
      "dm": {
        "project_id": "b.fb738b81-edf8-456d-be09-25d36fa673c9",
        "hub_id": "b.09ccd073-9048-4458-9100-69746c90f7b2"
      },
      "selected_at": "2025-12-17T20:30:00.000Z"
    }
  ]
}
```

## API Endpoints

The Flask application provides these REST endpoints:

- `GET /` - Serve the main UI
- `GET /api/status` - Check authentication and system status
- `GET /api/hubs` - List accessible hubs
- `GET /api/projects/<account_id>` - List projects for a hub
- `POST /api/select` - Process selection and write contract

## Error Handling

The application provides clear error messages for common issues:

### Authentication Errors
- **Missing credentials**: Guides user to check env file locations
- **Invalid refresh token**: Suggests re-running 3-leg bootstrap
- **Token expiration**: Provides re-authentication guidance

### API Errors
- **Network connectivity**: Suggests checking internet connection
- **Permission issues**: Guides user to verify app permissions
- **Resource not found**: Helps validate account/project IDs

### Validation Errors
- **Missing selections**: Requires both hub and project selection
- **Invalid data**: Validates contract schema before writing

## Troubleshooting

### Application Won't Start
1. Verify Python dependencies are installed: `pip list | findstr Flask`
2. Check that authentication files exist in expected locations
3. Ensure no other service is using port 5000

### Authentication Failures
1. Verify `aps_3leg.env` contains valid `APS_CLIENT_ID` and `APS_CLIENT_SECRET`
2. Check that `aps_3leg.refresh_token.json` contains a valid refresh token
3. Re-run 3-leg OAuth bootstrap if tokens are expired

### API Connection Issues
1. Verify internet connectivity to `developer.api.autodesk.com`
2. Check corporate firewall settings for HTTPS access
3. Ensure user has appropriate ACC permissions

### No Hubs or Projects Found
1. Verify user account has access to ACC projects
2. Check that the APS app has appropriate scopes and permissions
3. Confirm the user is associated with the correct Autodesk account

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Web Browser   │◄──►│  Flask Server    │◄──►│  APS APIs       │
│                 │    │  (localhost:5000)│    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │  Contract File   │
                       │  projects.json   │
                       └──────────────────┘
```

## Dependencies

- **Flask 3.0.0**: Web framework
- **requests 2.31.0**: HTTP client for APS APIs  
- **python-dotenv 1.0.0**: Environment file loading

## Security Notes

- The application runs on localhost only (not exposed externally)
- Credentials are loaded from local environment files
- No credentials are logged or transmitted in error messages
- Uses HTTPS for all APS API communications

## Integration

This tool is designed to integrate with existing MCP2 workflows:

1. **Input**: Existing 3-leg OAuth artifacts
2. **Process**: Human-driven hub/project selection
3. **Output**: Standardized `projects.json` contract
4. **Downstream**: Other automation tools consume the contract

The contract file location (`C:\Dev\MCP2\outputs\projects.json`) is the canonical handoff point for downstream automation.



