#!/usr/bin/env python3
"""
Contract Writer for Hub Project Picker

Generates projects.json contract file with exact schema compliance
"""

import json
import os
import re
import shutil
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any


class ContractWriter:
    """Writes projects.json contract with established schema"""
    
    def __init__(self):
        # Contract output location (root MCP2 outputs directory)
        self.output_path = Path("C:/Dev/MCP2/outputs/projects.json")
    
    def write_contract(self, hub: Dict[str, Any], project: Dict[str, Any]) -> None:
        """
        Write projects.json contract for selected hub and project
        
        Args:
            hub: Hub data with acc_hub_id, acc_account_id, and name
            project: Project data with acc_project_id and name
        """
        now = datetime.utcnow().isoformat() + "Z"
        
        # Build single project entry with exact schema from selector_core.py
        project_entry = {
            "name": project["name"],
            "acc": {
                "project_id": project["acc_project_id"]
            },
            "dm": {
                "project_id": project.get("dm_project_id", f"b.{project['acc_project_id']}"),  # Use dm_project_id if available
                "hub_id": hub["acc_hub_id"]  # Use hub ID with 'b.' prefix
            },
            "selected_at": now
        }
        
        # Generate contract-compliant output
        output_data = {
            "generated_at": now,
            "generated_by": {
                "tool": "hub_project_picker",
                "auth_mode": "3leg"
            },
            "grounding": {
                "retrieved_at": now,
                "sources": [
                    {
                        "title": "APS OAuth v2 Token Endpoint",
                        "ref": "https://aps.autodesk.com/en/docs/oauth/v2/reference/http/token/"
                    },
                    {
                        "title": "APS Data Management Hubs API",
                        "ref": "https://aps.autodesk.com/en/docs/data/v1/reference/http/hubs-GET/"
                    },
                    {
                        "title": "APS Data Management API - List Projects in Hub",
                        "ref": "https://aps.autodesk.com/en/docs/data/v1/reference/http/hubs-hub_id-projects-GET/"
                    }
                ]
            },
            "hub": {
                "acc_hub_id": hub["acc_hub_id"],
                "acc_account_id": hub["acc_account_id"],
                "name": hub["name"]
            },
            "projects": [project_entry]  # Single project as selected by user
        }
        
        # Ensure output directory exists
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write projects.json with proper formatting
        with open(self.output_path, 'w') as f:
            json.dump(output_data, f, indent=2)
    
    def get_output_path(self) -> str:
        """Get the output file path as string"""
        return str(self.output_path)
    
    def validate_contract_schema(self, hub: Dict[str, Any], project: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that hub and project data can generate a valid contract
        
        Returns:
            dict: Validation result with status and any errors
        """
        errors = []
        
        # Validate hub data
        required_hub_fields = ["acc_hub_id", "acc_account_id", "name"]
        for field in required_hub_fields:
            if field not in hub or not hub[field]:
                errors.append(f"Hub missing required field: {field}")
        
        # Validate project data
        required_project_fields = ["acc_project_id", "name"]
        for field in required_project_fields:
            if field not in project or not project[field]:
                errors.append(f"Project missing required field: {field}")
        
        # Validate hub ID format (should start with 'b.')
        if "acc_hub_id" in hub and not hub["acc_hub_id"].startswith("b."):
            errors.append(f"Hub ID should start with 'b.': {hub['acc_hub_id']}")
        
        # Validate account ID format (should not start with 'b.')
        if "acc_account_id" in hub and hub["acc_account_id"].startswith("b."):
            errors.append(f"Account ID should not start with 'b.': {hub['acc_account_id']}")
        
        if errors:
            return {
                "status": "error",
                "errors": errors
            }
        else:
            return {
                "status": "success",
                "message": "Contract schema validation passed"
            }
    
    def generate_workspace_slug(self, hub: Dict[str, Any], project: Dict[str, Any]) -> str:
        """
        Generate workspace slug from hub + project names
        Input: hub dict with 'name', project dict with 'name'
        Output: lowercase slug, [a-z0-9_], max 64 chars
        Example: "ACS RnD" + "Daikin" -> "acs_rnd_daikin"
        """
        # Extract names
        hub_name = hub.get("name", "").strip()
        project_name = project.get("name", "").strip()
        
        # Combine names
        combined = f"{hub_name}_{project_name}"
        
        # Convert to lowercase
        slug = combined.lower()
        
        # Replace spaces and special chars with underscores
        slug = re.sub(r'[^a-z0-9_]', '_', slug)
        
        # Collapse multiple underscores
        slug = re.sub(r'_+', '_', slug)
        
        # Trim leading/trailing underscores
        slug = slug.strip('_')
        
        # Ensure not empty
        if not slug:
            slug = "workspace"
        
        # Truncate to max 64 chars
        if len(slug) > 64:
            slug = slug[:64].rstrip('_')
        
        return slug
    
    def validate_workspace_slug(self, slug: str, allow_overwrite: bool = False) -> Dict[str, Any]:
        """
        Validate workspace slug format and conflicts
        Input: slug string, overwrite flag
        Output: {"valid": bool, "errors": List[str], "path": str}
        Rules: non-empty, [a-z0-9_], <=64 chars, directory conflict check
        """
        errors = []
        workspace_path = Path(f"C:/Dev/MCP2/projects/{slug}")
        
        # Check if slug is empty
        if not slug or not slug.strip():
            errors.append("Workspace slug cannot be empty")
        
        # Check slug format
        if not re.match(r'^[a-z0-9_]+$', slug):
            errors.append("Workspace slug must contain only lowercase letters, numbers, and underscores")
        
        # Check length
        if len(slug) > 64:
            errors.append("Workspace slug must be 64 characters or less")
        
        # Check for directory conflicts
        if workspace_path.exists():
            if not allow_overwrite:
                # Check if directory is empty
                try:
                    if any(workspace_path.iterdir()):
                        errors.append("Directory already exists and is not empty")
                    else:
                        # Empty directory is OK
                        pass
                except OSError:
                    errors.append("Cannot access existing directory")
            # If allow_overwrite is True, no error for existing directory
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "path": str(workspace_path)
        }
    
    def get_workspace_paths(self, workspace_slug: str) -> Dict[str, str]:
        """
        Generate all workspace paths for given slug
        Input: workspace slug
        Output: {"root": str, "contracts": str, "inputs": str, "generated": str, "validation_cases": str, "runs": str}
        """
        root = Path(f"C:/Dev/MCP2/projects/{workspace_slug}")
        
        return {
            "root": str(root),
            "contracts": str(root / "contracts"),
            "inputs": str(root / "inputs"),
            "generated": str(root / "generated"),
            "validation_cases": str(root / "validation_cases"),
            "runs": str(root / "runs")
        }
    
    def create_project_workspace(self, hub: Dict[str, Any], project: Dict[str, Any], workspace_slug: str) -> Dict[str, str]:
        """
        Create complete workspace structure
        Input: hub dict, project dict, validated slug
        Output: {"workspace_root": str, "contracts_path": str, "workspace_contract": str, "canonical_copy": str}
        Creates: folder structure + workspace.json + projects.canonical.json + README files
        """
        # Validate inputs
        if not workspace_slug:
            raise ValueError("Workspace slug is required")
        
        validation = self.validate_workspace_slug(workspace_slug, allow_overwrite=False)
        if not validation["valid"]:
            raise ValueError(f"Invalid workspace slug: {', '.join(validation['errors'])}")
        
        # Get all paths
        paths = self.get_workspace_paths(workspace_slug)
        root_path = Path(paths["root"])
        
        try:
            # Create directory structure
            directories = [
                "contracts",
                "inputs/transcripts", 
                "inputs/notes",
                "generated/intent",
                "generated/change_plans",
                "generated/specs",
                "runs",
                "validation_cases"
            ]
            
            for dir_path in directories:
                (root_path / dir_path).mkdir(parents=True, exist_ok=True)
            
            # Create workspace.json
            now = datetime.utcnow().isoformat() + "Z"
            workspace_contract = {
                "workspace_slug": workspace_slug,
                "created_at": now,
                "created_by": "hub_project_picker",
                "version": "1.0",
                "paths": {
                    "root": paths["root"].replace("\\", "/"),
                    "contracts": paths["contracts"].replace("\\", "/"),
                    "inputs": paths["inputs"].replace("\\", "/"),
                    "generated": paths["generated"].replace("\\", "/"),
                    "validation_cases": paths["validation_cases"].replace("\\", "/"),
                    "runs": paths["runs"].replace("\\", "/")
                },
                "selected_hub": {
                    "acc_hub_id": hub["acc_hub_id"],
                    "acc_account_id": hub["acc_account_id"],
                    "name": hub["name"]
                },
                "selected_project": {
                    "acc_project_id": project["acc_project_id"],
                    "dm_project_id": project.get("dm_project_id", f"b.{project['acc_project_id']}"),
                    "name": project["name"]
                },
                "canonical_binding": "C:/Dev/MCP2/outputs/projects.json",
                "notes": [
                    "This workspace is NON-CANONICAL and for project organization only",
                    "All execution uses canonical binding at outputs/projects.json",
                    "All execution outputs go to C:/Dev/MCP2/outputs/runs/"
                ]
            }
            
            workspace_contract_path = root_path / "contracts" / "workspace.json"
            with open(workspace_contract_path, 'w') as f:
                json.dump(workspace_contract, f, indent=2)
            
            # Copy canonical projects.json
            canonical_source = Path("C:/Dev/MCP2/outputs/projects.json")
            canonical_copy_path = root_path / "contracts" / "projects.canonical.json"
            
            if canonical_source.exists():
                shutil.copy2(canonical_source, canonical_copy_path)
            else:
                # Create empty canonical copy if source doesn't exist yet
                with open(canonical_copy_path, 'w') as f:
                    json.dump({}, f, indent=2)
            
            # Create main README.md
            readme_content = f"""# {project['name']} Project Workspace

This workspace organizes project-specific inputs, generated artifacts, and validation cases for the **{project['name']}** project in the **{hub['name']}** hub.

## Important Notes

- **This workspace is NON-CANONICAL** - it's for project organization only
- **All execution uses the canonical binding**: `C:/Dev/MCP2/outputs/projects.json`
- **All execution outputs go to**: `C:/Dev/MCP2/outputs/runs/`

## Directory Structure

- `contracts/` - Workspace metadata and canonical contract copy
- `inputs/` - Customer transcripts and project notes
- `generated/` - Generated intent, change plans, and batch specs
- `validation_cases/` - Validation runbooks for this project
- `runs/` - Pointer to canonical execution outputs

## Validation Cases

Run validation cases from the canonical execution root:

```powershell
cd C:\\Dev\\MCP2

# Case 1: Read-only validation
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py run --suite acc-assets --run-id {workspace_slug}_case1_readonly

# Case 2: Create + verify + patch (requires generated specs)
# See validation_cases/case2_create_verify_patch.md for details

# Case 3: Transcript-driven dry-run (requires transcripts)
# See validation_cases/case3_transcript_dryrun.md for details
```

## Project Details

- **Hub**: {hub['name']} (`{hub['acc_hub_id']}`)
- **Project**: {project['name']} (`{project['acc_project_id']}`)
- **Workspace Created**: {now}
- **Canonical Contract**: `C:/Dev/MCP2/outputs/projects.json`
"""
            
            readme_path = root_path / "README.md"
            with open(readme_path, 'w', encoding='utf-8') as f:
                f.write(readme_content)
            
            # Create runs/README.md
            runs_readme_content = """# Execution Outputs

All execution artifacts are stored in the canonical location:
`C:\\Dev\\MCP2\\outputs\\runs\\`

This workspace does NOT contain execution outputs.
Use the validation case commands to run and verify executions.

## Recent Runs
Check: `C:\\Dev\\MCP2\\outputs\\runs\\` for run directories.

## Validation Commands
All commands must be run from the canonical execution root: `C:\\Dev\\MCP2`

See the validation case runbooks in `../validation_cases/` for specific commands.
"""
            
            runs_readme_path = root_path / "runs" / "README.md"
            with open(runs_readme_path, 'w', encoding='utf-8') as f:
                f.write(runs_readme_content)
            
            # Create validation case runbooks (will be created by separate function)
            self._create_validation_runbooks(root_path, workspace_slug)
            
            return {
                "workspace_root": str(root_path),
                "contracts_path": str(root_path / "contracts"),
                "workspace_contract": str(workspace_contract_path),
                "canonical_copy": str(canonical_copy_path)
            }
            
        except OSError as e:
            raise OSError(f"Failed to create workspace structure: {e}")
        except Exception as e:
            raise ValueError(f"Workspace creation failed: {e}")
    
    def _create_validation_runbooks(self, workspace_root: Path, workspace_slug: str) -> None:
        """Create validation case runbook files"""
        validation_cases_dir = workspace_root / "validation_cases"
        
        # Case 1: Read-only validation
        case1_content = f"""# Case 1: Read-Only Validation

## Prerequisites
- Hub and project selected via picker
- Canonical contract exists: `C:\\Dev\\MCP2\\outputs\\projects.json`
- 3-leg OAuth token available

## Objective
Validate complete ACC Assets discovery and verification workflow without any mutations.

## Commands
```powershell
# Navigate to canonical execution root
cd C:\\Dev\\MCP2

# Run full Assets suite (read-only discovery + list operations)
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py run --suite acc-assets --run-id {workspace_slug}_case1_readonly

# Strict verification of all artifacts
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py verify --run .\\outputs\\runs\\{workspace_slug}_case1_readonly\\acc-assets --strict
```

## Expected Artifacts (Canonical Location)
- `C:\\Dev\\MCP2\\outputs\\runs\\{workspace_slug}_case1_readonly\\acc-assets\\run.summary.json`
- `C:\\Dev\\MCP2\\outputs\\runs\\{workspace_slug}_case1_readonly\\acc-assets\\v1__categories\\response.body.json`
- `C:\\Dev\\MCP2\\outputs\\runs\\{workspace_slug}_case1_readonly\\acc-assets\\v1__asset_statuses\\response.body.json`
- `C:\\Dev\\MCP2\\outputs\\runs\\{workspace_slug}_case1_readonly\\acc-assets\\v2__assets\\response.body.json`

## Pass/Fail Gates
- ✅ **Discovery Gate**: All v1 discovery specs (categories, statuses, custom-attributes) return HTTP 200
- ✅ **List Gate**: v2 assets list returns HTTP 200 with pagination metadata
- ✅ **Verification Gate**: `verify --strict` passes with no warnings or errors
- ✅ **Artifact Gate**: All deterministic outputs present and valid JSON
- ✅ **Count Gate**: run.summary.json shows all specs with "ok" status

## Failure Troubleshooting
- HTTP 401/403: Check 3-leg token validity
- HTTP 404: Verify project ID in canonical contract
- Verification failures: Check artifact JSON validity and required fields
"""
        
        case1_path = validation_cases_dir / "case1_readonly.md"
        with open(case1_path, 'w', encoding='utf-8') as f:
            f.write(case1_content)
        
        # Case 2: Create + verify + patch
        case2_content = f"""# Case 2: Create + Verify + Single PATCH

## Prerequisites
- Case 1 (read-only) passed successfully
- Generated create specs in `generated\\specs\\` (if using transcript workflow)
- Asset category and status mappings identified

## Objective
Validate create → verify → update workflow with minimal assets (≤3) using production-safe operations.

## Commands
```powershell
# Navigate to canonical execution root
cd C:\\Dev\\MCP2

# Step 1: Create minimal test assets (≤3)
# Use existing or generated batch-create spec
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py run --spec .\\docs\\api_refs\\aps_acc\\batch_specs\\assets\\v2__assets_batch_create.batch_spec.md --run-id {workspace_slug}_case2_create

# Step 2: Extract created asset IDs and verify via batch-get
# Manual step: Copy asset IDs from create response to verification spec
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py run --spec projects\\{workspace_slug}\\generated\\specs\\v2__assets_batch_get_verify.md --run-id {workspace_slug}_case2_verify

# Step 3: Single-asset PATCH status update (NOT batch-patch)
# Manual step: Use single asset ID for PATCH operation
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\reusable\\batch_runners\\assets_v2\\run_assets_v2_batch.py --spec projects\\{workspace_slug}\\generated\\specs\\v2__single_asset_patch.md --run-id {workspace_slug}_case2_patch
```

## Expected Artifacts (Canonical Location)
- `outputs\\runs\\{workspace_slug}_case2_create\\acc-assets\\v2__assets_batch_create\\response.body.json`
- `outputs\\runs\\{workspace_slug}_case2_verify\\acc-assets\\v2__assets_batch_get\\response.body.json`
- `outputs\\runs\\{workspace_slug}_case2_patch\\response.body.json`

## Pass/Fail Gates
- ✅ **Create Gate**: batch-create returns HTTP 200/201 with valid asset IDs in response
- ✅ **Verify Gate**: batch-get returns created assets with correct attributes and categories
- ✅ **Update Gate**: Single PATCH returns HTTP 200 with updated status field
- ✅ **Consistency Gate**: Created asset count matches verification count (≤3)
- ✅ **ID Integrity Gate**: Asset IDs consistent across create/verify/patch operations

## Failure Troubleshooting
- Create failures: Check category/status mappings and required fields
- Verify failures: Ensure asset IDs copied correctly from create response
- PATCH failures: Verify single-asset endpoint format and status values
"""
        
        case2_path = validation_cases_dir / "case2_create_verify_patch.md"
        with open(case2_path, 'w', encoding='utf-8') as f:
            f.write(case2_content)
        
        # Case 3: Transcript-driven dry-run
        case3_content = f"""# Case 3: Transcript-Driven Dry-Run

## Prerequisites
- Customer transcript in `inputs\\transcripts\\`
- Project context notes in `inputs\\notes\\`
- Helper scripts available (or documented as TODO)

## Objective
Parse customer transcript → structured intent → change plan → generated specs (NO EXECUTION).
Validate the complete workflow without making any API calls.

## Commands (Dry-Run Only)
```powershell
# Navigate to workspace for input processing
cd C:\\Dev\\MCP2\\projects\\{workspace_slug}

# TODO: Implement helper scripts as needed
# Step 1: Parse transcript to structured intent
# C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe C:\\Dev\\MCP2\\scripts\\reusable\\transcript_parser.py --input inputs\\transcripts\\customer_requirements.md --output generated\\intent\\structured_intent.json

# Step 2: Generate asset change plan from intent
# C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe C:\\Dev\\MCP2\\scripts\\reusable\\intent_to_plan.py --intent generated\\intent\\structured_intent.json --output generated\\change_plans\\asset_change_plan.json

# Step 3: Generate executable batch specs from change plan (DRY RUN)
# C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe C:\\Dev\\MCP2\\scripts\\reusable\\plan_to_specs.py --plan generated\\change_plans\\asset_change_plan.json --output generated\\specs\\ --dry-run

# Step 4: Validate generated specs without execution
cd C:\\Dev\\MCP2
C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py verify --dir projects\\{workspace_slug}\\generated\\specs --dry-run

# Execution command for approval (DO NOT RUN)
Write-Host "After approval, execute with:"
Write-Host "cd C:\\Dev\\MCP2"
Write-Host "C:\\Dev\\MCP2\\.venv\\Scripts\\python.exe .\\scripts\\cli\\run_specs.py run --dir projects\\{workspace_slug}\\generated\\specs --run-id {workspace_slug}_case3_execution"
```

## Expected Artifacts (Non-Canonical)
- `generated\\intent\\structured_intent.json` - Parsed customer requirements
- `generated\\change_plans\\asset_change_plan.json` - Executable change plan
- `generated\\specs\\v2__assets_batch_create_custom.md` - Generated create spec
- `generated\\specs\\v2__assets_batch_get_verify.md` - Generated verification spec

## Pass/Fail Gates
- ✅ **Parse Gate**: Transcript successfully parsed to valid JSON intent structure
- ✅ **Plan Gate**: Intent converted to valid asset_change_plan.json with required fields
- ✅ **Spec Gate**: Change plan generates valid batch spec markdown files
- ✅ **Dry-Run Gate**: All generated specs pass syntax validation without execution
- ✅ **Schema Gate**: Generated JSON files validate against expected schemas

## Failure Troubleshooting
- Parse failures: Check transcript format and parser requirements
- Plan failures: Verify intent structure matches expected schema
- Spec failures: Check batch spec markdown format and JSON blocks
- Validation failures: Ensure generated specs follow established patterns
"""
        
        case3_path = validation_cases_dir / "case3_transcript_dryrun.md"
        with open(case3_path, 'w', encoding='utf-8') as f:
            f.write(case3_content)
    
    def bind_to_existing_workspace(self, hub: Dict[str, Any], project: Dict[str, Any], workspace_slug: str) -> Dict[str, str]:
        """
        Bind hub/project selection to existing workspace (no folder creation)
        Input: hub dict, project dict, existing workspace slug
        Output: {"workspace_root": str, "workspace_contract": str, "canonical_copy": str}
        Updates: workspace.json + projects.canonical.json in existing workspace
        """
        # Validate inputs
        if not workspace_slug:
            raise ValueError("Workspace slug is required")
        
        workspace_root = Path(f"C:/Dev/MCP2/projects/{workspace_slug}")
        
        # Validate workspace exists
        if not workspace_root.exists():
            raise ValueError(f"Workspace directory does not exist: {workspace_root}")
        
        if not workspace_root.is_dir():
            raise ValueError(f"Workspace path is not a directory: {workspace_root}")
        
        # Ensure contracts directory exists
        contracts_dir = workspace_root / "contracts"
        contracts_dir.mkdir(exist_ok=True)
        
        try:
            # Create/update workspace.json
            now = datetime.utcnow().isoformat() + "Z"
            workspace_contract = {
                "workspace_slug": workspace_slug,
                "updated_at": now,
                "bound_by": "hub_project_picker",
                "version": "1.0",
                "paths": {
                    "root": str(workspace_root).replace("\\", "/"),
                    "contracts": str(contracts_dir).replace("\\", "/")
                },
                "selected_hub": {
                    "acc_hub_id": hub["acc_hub_id"],
                    "acc_account_id": hub["acc_account_id"],
                    "name": hub["name"]
                },
                "selected_project": {
                    "acc_project_id": project["acc_project_id"],
                    "dm_project_id": project.get("dm_project_id", f"b.{project['acc_project_id']}"),
                    "name": project["name"]
                },
                "canonical_binding": "C:/Dev/MCP2/outputs/projects.json",
                "notes": [
                    "This workspace is NON-CANONICAL and for project organization only",
                    "All execution uses canonical binding at outputs/projects.json",
                    "All execution outputs go to C:/Dev/MCP2/outputs/runs/"
                ]
            }
            
            workspace_contract_path = contracts_dir / "workspace.json"
            with open(workspace_contract_path, 'w', encoding='utf-8') as f:
                json.dump(workspace_contract, f, indent=2)
            
            # Copy canonical projects.json
            canonical_source = Path("C:/Dev/MCP2/outputs/projects.json")
            canonical_copy_path = contracts_dir / "projects.canonical.json"
            
            if canonical_source.exists():
                shutil.copy2(canonical_source, canonical_copy_path)
            else:
                # Create empty canonical copy if source doesn't exist yet
                with open(canonical_copy_path, 'w', encoding='utf-8') as f:
                    json.dump({}, f, indent=2)
            
            return {
                "workspace_root": str(workspace_root),
                "workspace_contract": str(workspace_contract_path),
                "canonical_copy": str(canonical_copy_path)
            }
            
        except OSError as e:
            raise OSError(f"Failed to bind to workspace: {e}")
        except Exception as e:
            raise ValueError(f"Workspace binding failed: {e}")



