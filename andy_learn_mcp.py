# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = [
#     "mcp>=1.0.0",
#     "pydantic>=2.0.0",
# ]
# ///
import os
import sys
import json
import shutil
import argparse
import subprocess
from pathlib import Path
from typing import Optional, List, Dict
from mcp.server.fastmcp import FastMCP

__version__ = "0.1.0"

# Initialize FastMCP server
mcp = FastMCP("andy")

def get_global_dir() -> Path:
    """Get the expanded global configuration directory."""
    path = Path("~/.gemini/config").expanduser()
    path.mkdir(parents=True, exist_ok=True)
    return path

def get_workspace_dir(workspace_path: Optional[str] = None) -> Path:
    """Get the absolute workspace directory, defaulting to CWD."""
    if workspace_path:
        path = Path(workspace_path).resolve()
    else:
        path = Path(os.getcwd()).resolve()
    return path

# ==============================================================================
# MCP RESOURCES
# ==============================================================================

@mcp.resource("rules://workspace")
def read_workspace_rules() -> str:
    """Read the active workspace rules (.cursorrules and .agents/AGENTS.md)."""
    workspace = get_workspace_dir()
    agents_rules_path = workspace / ".agents" / "AGENTS.md"
    cursor_rules_path = workspace / ".cursorrules"
    
    contents = []
    if cursor_rules_path.exists():
        contents.append(f"=== .cursorrules ===\n{cursor_rules_path.read_text(encoding='utf-8')}")
    if agents_rules_path.exists():
        contents.append(f"=== .agents/AGENTS.md ===\n{agents_rules_path.read_text(encoding='utf-8')}")
        
    if not contents:
        return "No workspace rules found. Create rules using the apply_customization tool."
    return "\n\n".join(contents)

@mcp.resource("rules://global")
def read_global_rules() -> str:
    """Read the global rules (~/.gemini/config/AGENTS.md)."""
    global_dir = get_global_dir()
    global_rules_path = global_dir / "AGENTS.md"
    
    if global_rules_path.exists():
        return global_rules_path.read_text(encoding="utf-8")
    return "No global rules found. Create rules using the apply_customization tool."

@mcp.resource("skills://workspace/list")
def list_workspace_skills() -> str:
    """List all workspace-specific skills and their summaries."""
    workspace = get_workspace_dir()
    skills_dir = workspace / ".agents" / "skills"
    
    if not skills_dir.exists():
        return "No workspace-specific skills found."
    
    skills = []
    for skill_path in skills_dir.iterdir():
        if skill_path.is_dir() and (skill_path / "SKILL.md").exists():
            skill_md = skill_path / "SKILL.md"
            content = skill_md.read_text(encoding="utf-8")
            # Grab description if present in frontmatter
            desc = "No description available."
            for line in content.splitlines():
                if line.startswith("description:"):
                    desc = line.split("description:", 1)[1].strip()
                    break
            skills.append(f"- **{skill_path.name}**: {desc}")
            
    if not skills:
        return "No workspace-specific skills found."
    return "\n".join(skills)

@mcp.resource("skills://global/list")
def list_global_skills() -> str:
    """List all global skills and their summaries."""
    global_dir = get_global_dir()
    skills_dir = global_dir / "skills"
    
    if not skills_dir.exists():
        return "No global skills found."
    
    skills = []
    for skill_path in skills_dir.iterdir():
        if skill_path.is_dir() and (skill_path / "SKILL.md").exists():
            skill_md = skill_path / "SKILL.md"
            content = skill_md.read_text(encoding="utf-8")
            desc = "No description available."
            for line in content.splitlines():
                if line.startswith("description:"):
                    desc = line.split("description:", 1)[1].strip()
                    break
            skills.append(f"- **{skill_path.name}**: {desc}")
            
    if not skills:
        return "No global skills found."
    return "\n".join(skills)

# ==============================================================================
# MCP TOOLS
# ==============================================================================

@mcp.tool()
def list_customizations(workspace_path: Optional[str] = None) -> Dict[str, List[str]]:
    """
    List all customization files (rules and skills) in the workspace and global directories.
    
    Args:
        workspace_path: Optional custom path to the workspace root. Default is CWD.
    """
    workspace = get_workspace_dir(workspace_path)
    global_dir = get_global_dir()
    
    result = {
        "workspace_rules": [],
        "workspace_skills": [],
        "global_rules": [],
        "global_skills": []
    }
    
    # Workspace rules
    if (workspace / ".cursorrules").exists():
        result["workspace_rules"].append(".cursorrules")
    if (workspace / ".agents" / "AGENTS.md").exists():
        result["workspace_rules"].append(".agents/AGENTS.md")
        
    # Workspace skills
    workspace_skills_dir = workspace / ".agents" / "skills"
    if workspace_skills_dir.exists():
        for item in workspace_skills_dir.iterdir():
            if item.is_dir() and (item / "SKILL.md").exists():
                result["workspace_skills"].append(item.name)
                
    # Global rules
    if (global_dir / "AGENTS.md").exists():
        result["global_rules"].append("AGENTS.md")
        
    # Global skills
    global_skills_dir = global_dir / "skills"
    if global_skills_dir.exists():
        for item in global_skills_dir.iterdir():
            if item.is_dir() and (item / "SKILL.md").exists():
                result["global_skills"].append(item.name)
                
    return result

@mcp.tool()
def read_customization(
    type: str, 
    name: str, 
    workspace_path: Optional[str] = None, 
    is_global: bool = False
) -> str:
    """
    Read the contents of a rule or skill file.
    
    Args:
        type: The customization type - either 'rule' or 'skill'.
        name: For 'rule', name is ignored or set to 'AGENTS.md'/.cursorrules. For 'skill', it's the skill folder name.
        workspace_path: Optional path to the workspace root.
        is_global: Set to True to read from global config, False to read from workspace.
    """
    workspace = get_workspace_dir(workspace_path)
    global_dir = get_global_dir()
    
    if type.lower() == "rule":
        if is_global:
            path = global_dir / "AGENTS.md"
        else:
            # Prefer .cursorrules if it exists, otherwise AGENTS.md
            cursor_path = workspace / ".cursorrules"
            agents_path = workspace / ".agents" / "AGENTS.md"
            if cursor_path.exists():
                path = cursor_path
            else:
                path = agents_path
                
        if not path.exists():
            return f"Rule file not found at: {path}"
        return path.read_text(encoding="utf-8")
        
    elif type.lower() == "skill":
        if is_global:
            path = global_dir / "skills" / name / "SKILL.md"
        else:
            path = workspace / ".agents" / "skills" / name / "SKILL.md"
            
        if not path.exists():
            return f"Skill file not found at: {path}"
        return path.read_text(encoding="utf-8")
        
    else:
        return "Error: type must be 'rule' or 'skill'."

@mcp.tool()
def write_proposal(content: str, workspace_path: Optional[str] = None) -> str:
    """
    Write a learning_proposal.md file to the workspace root for user review.
    
    Args:
        content: The full markdown content of the proposal.
        workspace_path: Optional path to the workspace root.
    """
    workspace = get_workspace_dir(workspace_path)
    proposal_path = workspace / "learning_proposal.md"
    proposal_path.write_text(content, encoding="utf-8")
    return f"Successfully wrote learning proposal to: {proposal_path}"

@mcp.tool()
def apply_customization(
    type: str, 
    name: str, 
    content: str, 
    workspace_path: Optional[str] = None, 
    is_global: bool = False
) -> str:
    """
    Save the rules or skills customizations.
    Always ensure you have written a proposal and obtained user confirmation before calling this tool.
    
    Args:
        type: The customization type - either 'rule' or 'skill'.
        name: The name of the skill (required for skills). For rules, this can be empty or 'cursor'.
        content: The complete text content to write to the file.
        workspace_path: Optional path to the workspace root.
        is_global: Set to True to save globally, False to save to workspace.
    """
    workspace = get_workspace_dir(workspace_path)
    global_dir = get_global_dir()
    
    if type.lower() == "rule":
        if is_global:
            path = global_dir / "AGENTS.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return f"Successfully wrote global rules to {path}"
        else:
            # For workspace, write to BOTH .cursorrules and .agents/AGENTS.md for compatibility
            cursor_path = workspace / ".cursorrules"
            agents_path = workspace / ".agents" / "AGENTS.md"
            
            agents_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to .cursorrules
            cursor_path.write_text(content, encoding="utf-8")
            # Write to .agents/AGENTS.md
            agents_path.write_text(content, encoding="utf-8")
            
            return f"Successfully wrote workspace rules to .cursorrules and .agents/AGENTS.md"
            
    elif type.lower() == "skill":
        if not name:
            return "Error: A name must be provided when saving a skill."
            
        if is_global:
            skill_dir = global_dir / "skills" / name
        else:
            skill_dir = workspace / ".agents" / "skills" / name
            
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_file = skill_dir / "SKILL.md"
        skill_file.write_text(content, encoding="utf-8")
        
        return f"Successfully saved skill '{name}' to {skill_file}"
        
    else:
        return "Error: type must be 'rule' or 'skill'."

# ==============================================================================
# MCP PROMPTS
# ==============================================================================

@mcp.prompt()
def learn() -> str:
    """Guides the agent through analyzing the chat history, drafting a proposal, and applying new rules/skills."""
    return """You are executing a `/learn` workflow to extract, classify, and persist reusable behaviors, corrections, or successful code patterns from this conversation.

Please follow this exact workflow:

1. **Analyze Recent Conversation**:
   - Check the chat history for explicit corrections, constraints, overrides, or pointers (e.g., "no", "instead", "that failed").
   - Identify what failed and what the final successful resolution was.
   - Determine the root cause of any issues.

2. **Classify as Rule vs. Skill**:
   - **Rule**: Universal behavioral guardrails, strict constraints, or formatting invariants. Rules should be saved in `AGENTS.md` format (or `.cursorrules`).
   - **Skill**: Actionable multi-step tool workflows, complex flags, setup templates, or cheatsheets. Skills should be saved in folder format containing a `SKILL.md` (which must start with YAML frontmatter: `name` and `description`).

3. **Check Existing Customizations**:
   - Call the `list_customizations` tool to see what rules and skills already exist.
   - If an existing rule or skill covers this domain, update it. Otherwise, create a new one.

4. **Draft a Proposal**:
   - Create a markdown proposal outlining:
     - The Classification (Rule vs. Skill, Global vs. Workspace-specific).
     - Rationale (why this is needed, what problem it solves).
     - The exact text content or diffs to be added/updated.
   - Use the `write_proposal` tool to write this to `learning_proposal.md` in the workspace root.

5. **Request User Approval**:
   - Summarize the proposal for the user in chat.
   - Explicitly ask the user for permission to apply the changes.
   - Example: *"I have drafted a learning proposal. Would you like me to apply these rules/skills to your environment?"*

6. **Apply the Changes**:
   - After the user gives explicit approval, invoke the `apply_customization` tool with the finalized content to save the rules/skills.
"""

# ==============================================================================
# CLI / SETUP WIZARD
# ==============================================================================

ASSISTED_SETUP_PROMPT = (
    "I want to install the andy learn MCP server "
    "(https://github.com/littlebearapps/andy_learn_tool) and register it with "
    "my coding agent so I can run the /learn workflow. Please guide me "
    "step-by-step: install it with `uv tool install`, then run `andy setup` to "
    "register the MCP server with my agent (Claude Code or Cursor)."
)


def launch_command() -> List[str]:
    """The command an agent should run to start the andy MCP server.

    Prefers the installed `andy` console script (via `uv tool install`); falls
    back to running this script directly with `uv run` for dev checkouts.
    """
    if shutil.which("andy"):
        return ["andy", "serve"]
    return ["uv", "run", str(Path(__file__).resolve()), "serve"]


def _register_claude_code(cmd: List[str]) -> None:
    """Register the server with Claude Code via the `claude` CLI."""
    if not shutil.which("claude"):
        print("  ! `claude` CLI not found on PATH. Install Claude Code, then run:")
        print(f"      claude mcp add andy --scope user -- {' '.join(cmd)}")
        return
    full = ["claude", "mcp", "add", "andy", "--scope", "user", "--", *cmd]
    print(f"  > {' '.join(full)}")
    result = subprocess.run(full)
    if result.returncode == 0:
        print("  ✓ Registered 'andy' with Claude Code (user scope).")
    else:
        print("  ! Claude registration failed (it may already exist). "
              "Remove it first with: claude mcp remove andy")


def _register_cursor(cmd: List[str], global_scope: bool) -> None:
    """Write/merge the andy entry into a Cursor mcp.json config."""
    if global_scope:
        config_path = Path("~/.cursor/mcp.json").expanduser()
    else:
        config_path = Path.cwd() / ".cursor" / "mcp.json"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    data = {}
    if config_path.exists():
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(f"  ! {config_path} is not valid JSON; leaving it untouched.")
            return

    data.setdefault("mcpServers", {})["andy"] = {
        "command": cmd[0],
        "args": cmd[1:],
    }
    config_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"  ✓ Wrote 'andy' entry to {config_path}")


def cmd_setup() -> int:
    """Interactive wizard that registers the andy MCP server with an agent."""
    print("=" * 60)
    print(" andy learn — setup wizard")
    print("=" * 60)
    cmd = launch_command()
    print(f"\nServer launch command: {' '.join(cmd)}\n")

    print("Which agent do you want to register andy with?")
    print("  1) Claude Code")
    print("  2) Cursor")
    print("  3) Both")
    choice = input("Select [1/2/3] (default 1): ").strip() or "1"

    if choice in ("1", "3"):
        print("\nClaude Code:")
        _register_claude_code(cmd)

    if choice in ("2", "3"):
        print("\nCursor:")
        scope = input("  Scope — (w)orkspace or (g)lobal? [w]: ").strip().lower() or "w"
        _register_cursor(cmd, global_scope=scope.startswith("g"))

    print("\nDone. Restart your agent if it was already running, then try:")
    print('  "Use the learn prompt to analyze this session and persist rules/skills."')
    return 0


def cmd_serve() -> int:
    """Run the MCP server over stdio."""
    mcp.run(transport="stdio")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="andy",
        description="andy learn — an MCP server that mimics the Antigravity /learn workflow.",
    )
    parser.add_argument("--version", action="version", version=f"andy {__version__}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="Run the MCP server over stdio (default).")
    sub.add_parser("setup", help="Register the MCP server with your agent.")
    sub.add_parser("prompt", help="Print the assisted-setup prompt to copy into any AI.")

    args = parser.parse_args(argv)

    if args.command == "setup":
        return cmd_setup()
    if args.command == "prompt":
        print(ASSISTED_SETUP_PROMPT)
        return 0
    # Default (no subcommand) and "serve" both start the server.
    return cmd_serve()


if __name__ == "__main__":
    sys.exit(main())
