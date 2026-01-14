#!/usr/bin/env python3
"""
Hub Project Picker Flask Application

A minimal web UI for explicit ACC Hub and Project selection
"""

import json
import os
from pathlib import Path
from flask import Flask, render_template, jsonify, request

from auth import AuthManager, AuthError
from aps_client import APSClient, APSError
from contract import ContractWriter


app = Flask(__name__)

# Initialize components
auth_manager = AuthManager()
aps_client = APSClient()
contract_writer = ContractWriter()


@app.route('/')
def index():
    """Serve the main UI page"""
    return render_template('index.html')


@app.route('/api/status')
def status():
    """Check authentication and API connection status"""
    try:
        # Validate authentication
        auth_status = auth_manager.validate_authentication()
        if auth_status["status"] != "success":
            return jsonify({
                "status": "error",
                "message": f"Authentication failed: {auth_status['message']}",
                "component": "authentication"
            }), 401
        
        # Validate API connection
        api_status = aps_client.validate_connection()
        if api_status["status"] != "success":
            return jsonify({
                "status": "error", 
                "message": f"API connection failed: {api_status['message']}",
                "component": "api"
            }), 500
        
        return jsonify({
            "status": "success",
            "message": "System ready",
            "hub_count": api_status["hub_count"]
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Unexpected error: {str(e)}",
            "component": "system"
        }), 500


@app.route('/api/hubs')
def get_hubs():
    """Get list of accessible hubs"""
    try:
        hubs = aps_client.get_hubs()
        return jsonify({
            "status": "success",
            "hubs": hubs
        })
    except APSError as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 400
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Unexpected error: {str(e)}"
        }), 500


@app.route('/api/projects/<hub_or_account_id>')
def get_projects(hub_or_account_id):
    """Get list of projects for a specific hub (accepts hub_id or account_id)"""
    try:
        projects = aps_client.get_projects(hub_or_account_id)
        return jsonify({
            "status": "success",
            "projects": projects
        })
    except APSError as e:
        # Try to parse structured error details
        try:
            error_details = json.loads(str(e))
            if "upstream" in error_details:
                # Return structured error with upstream details
                upstream = error_details["upstream"]
                status_code = upstream["status"]
                
                # Map upstream status codes appropriately
                if status_code in [400, 401, 403, 404, 429]:
                    response_status = status_code
                else:
                    response_status = 502  # Bad Gateway for other upstream errors
                
                return jsonify({
                    "status": "error",
                    "message": error_details["message"],
                    "upstream": upstream,
                    "next_steps": error_details.get("next_steps")
                }), response_status
            else:
                # Fallback for non-structured errors
                return jsonify({
                    "status": "error",
                    "message": str(e)
                }), 400
        except (json.JSONDecodeError, KeyError):
            # Fallback for non-JSON errors
            return jsonify({
                "status": "error",
                "message": str(e)
            }), 400
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Unexpected error: {str(e)}"
        }), 500


@app.route('/api/workspaces')
def get_workspaces():
    """List existing workspace directories under C:/Dev/MCP2/projects"""
    # Force reload trigger
    try:
        projects_dir = Path("C:/Dev/MCP2/projects")
        workspaces = []
        
        if projects_dir.exists() and projects_dir.is_dir():
            for item in projects_dir.iterdir():
                if item.is_dir():
                    workspace = {
                        "slug": item.name,
                        "path": str(item).replace("\\", "/")
                    }
                    workspaces.append(workspace)
        
        # Sort workspaces by slug for consistent ordering
        workspaces.sort(key=lambda x: x["slug"])
        
        return jsonify({
            "status": "success",
            "workspaces": workspaces
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to list workspaces: {str(e)}"
        }), 500


@app.route('/api/suggest-workspace', methods=['POST'])
def suggest_workspace():
    """Generate workspace slug suggestion"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "status": "error",
                "message": "No data provided"
            }), 400
        
        # Validate required fields
        required_fields = ['hub_id', 'hub_name', 'project_id', 'project_name']
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            return jsonify({
                "status": "error",
                "message": f"Missing required fields: {', '.join(missing_fields)}"
            }), 400
        
        # Create hub and project objects for slug generation
        hub = {
            "acc_hub_id": data["hub_id"],
            "name": data["hub_name"]
        }
        project = {
            "acc_project_id": data["project_id"],
            "name": data["project_name"]
        }
        
        # Generate suggested slug
        suggested_slug = contract_writer.generate_workspace_slug(hub, project)
        
        # Validate the suggested slug
        validation = contract_writer.validate_workspace_slug(suggested_slug, allow_overwrite=False)
        
        # Generate preview path
        preview_path = f"C:/Dev/MCP2/projects/{suggested_slug}"
        
        return jsonify({
            "status": "success",
            "suggested_slug": suggested_slug,
            "validation": {
                "valid": validation["valid"],
                "errors": validation["errors"]
            },
            "preview_path": preview_path
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Unexpected error: {str(e)}"
        }), 500


@app.route('/api/select', methods=['POST'])
def select_hub_project():
    """Process hub and project selection, write contract file, optionally create workspace"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "status": "error",
                "message": "No data provided"
            }), 400
        
        hub_id = data.get('hub_id')
        project_id = data.get('project_id')
        workspace_slug = data.get('workspace_slug')  # NEW: Optional workspace creation
        
        if not hub_id or not project_id:
            return jsonify({
                "status": "error",
                "message": "Both hub_id and project_id are required"
            }), 400
        
        # Get fresh hub and project data to ensure accuracy
        hubs = aps_client.get_hubs()
        selected_hub = None
        
        for hub in hubs:
            if hub["acc_hub_id"] == hub_id:
                selected_hub = hub
                break
        
        if not selected_hub:
            return jsonify({
                "status": "error",
                "message": f"Hub not found: {hub_id}"
            }), 404
        
        # Get projects for the selected hub
        projects = aps_client.get_projects(selected_hub["acc_hub_id"])
        selected_project = None
        
        for project in projects:
            if project["acc_project_id"] == project_id:
                selected_project = project
                break
        
        if not selected_project:
            return jsonify({
                "status": "error",
                "message": f"Project not found: {project_id}"
            }), 404
        
        # Validate contract schema
        validation = contract_writer.validate_contract_schema(selected_hub, selected_project)
        if validation["status"] != "success":
            return jsonify({
                "status": "error",
                "message": f"Contract validation failed: {', '.join(validation['errors'])}"
            }), 400
        
        # EXISTING BEHAVIOR: Write the canonical contract file (unchanged)
        contract_writer.write_contract(selected_hub, selected_project)
        
        # Prepare base response
        response_data = {
            "status": "success",
            "hub": {
                "name": selected_hub["name"],
                "id": selected_hub["acc_hub_id"]
            },
            "project": {
                "name": selected_project["name"],
                "id": selected_project["acc_project_id"]
            },
            "canonical_contract_path": contract_writer.get_output_path()
        }
        
        # NEW BEHAVIOR: Optional workspace binding (no creation)
        if workspace_slug and workspace_slug.strip():
            try:
                # Bind to existing workspace
                workspace_result = contract_writer.bind_to_existing_workspace(selected_hub, selected_project, workspace_slug.strip())
                
                # Enhanced response with workspace paths
                response_data.update({
                    "message": "Selection confirmed, contract written, and bound to workspace",
                    "workspace_root": workspace_result["workspace_root"],
                    "workspace_contract_path": workspace_result["workspace_contract"],
                    "local_canonical_copy_path": workspace_result["canonical_copy"]
                })
                
            except ValueError as e:
                return jsonify({
                    "status": "error",
                    "message": str(e)
                }), 400
            except Exception as e:
                return jsonify({
                    "status": "error",
                    "message": f"Workspace binding failed: {str(e)}"
                }), 500
        else:
            # No workspace binding requested
            response_data["message"] = "Selection confirmed and contract written"
        
        return jsonify(response_data)
        
    except APSError as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 400
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Unexpected error: {str(e)}"
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        "status": "error",
        "message": "Endpoint not found"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        "status": "error",
        "message": "Internal server error"
    }), 500


if __name__ == '__main__':
    print("Starting Hub Project Picker...")
    print(f"Contract output: {contract_writer.get_output_path()}")
    print("Open http://localhost:5000 in your browser")
    
    # Run Flask development server
    app.run(
        host='localhost',
        port=5000,
        debug=True,
        use_reloader=False  # Avoid double startup in debug mode
    )



