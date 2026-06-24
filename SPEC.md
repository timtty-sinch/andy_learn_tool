# Software Specification: `andy-learn` MCP Plugin (`SPEC.md`)

This document defines the architecture, exposed interfaces, directory structures, and step-by-step workflow specifications for the `/learn` Model Context Protocol (MCP) server.

---

## 1. Overview & System Context
The `andy-learn` (registered as `andy`) MCP server is a stdio-based utility designed to mimic the behavior of the Google Antigravity TUI slash command `/learn` in external agent harnesses like **Claude Code (Claude CLI)** and **Cursor**. 

It enables agents to inspect their own history, summarize corrections, generate formatted rules and skills, and write them back into the workspace or global directories after user approval.

```
       +-----------------------------------------+
       |   Agent Harness (Claude Code / Cursor)  |
       +--------------------+--------------------+
                            |
                            | Model Context Protocol (stdio)
                            v
       +--------------------+--------------------+
       |          "andy" MCP Server (Python)      |
       +-----+--------------------------------+--+
             |                                |
             | reads/writes                   | reads/writes
             v                                v
+------------+-------------+       +----------+------------+
| Workspace Config         |       | Global Config         |
| - .cursorrules           |       | - ~/.gemini/config/   |
| - .agents/AGENTS.md      |       |   AGENTS.md           |
| - .agents/skills/        |       | - ~/.gemini/config/   |
+--------------------------+       |   skills/             |
                                   +-----------------------+
```

---

## 2. Directory & Path Conventions

The server targets two configuration scopes: **Workspace-specific** and **Global**.

### A. Global Customizations
- **Root Path**: `~/.gemini/config/` (expanded on-the-fly to the current user's home directory).
- **Rules File**: `~/.gemini/config/AGENTS.md` (stores global guardrails, strict constraints, and formatting invariants).
- **Skills Directory**: `~/.gemini/config/skills/<skill-name>/` (contains a `SKILL.md` file representing actionable recipes or toolchains).

### B. Workspace-Specific Customizations
- **Root Path**: Current working directory of the spawned process (retrieved via `os.getcwd()` as CWD).
- **Rules Files**: 
  - `.cursorrules` (placed in workspace root for compatibility with Cursor).
  - `.agents/AGENTS.md` (placed in the workspace-specific configuration directory for compatibility with Antigravity and general harnesses).
- **Skills Directory**: `.agents/skills/<skill-name>/` (contains a `SKILL.md` file).

---

## 3. Protocol Interfaces (API Spec)

### A. Prompts
Prompts guide the LLM to follow the correct sequential workflow for learning.

#### `learn`
Exposes the `/learn` workflow instructions to the agent.
- **Description**: Guides the agent through analyzing history, drafting a proposal, and applying new rules/skills.
- **Output**: Returns the markdown system prompt instruction set.

---

### B. Tools
Tools allow the model to interact with the file system to inspect and write rules/skills.

#### `list_customizations`
- **Description**: Scan and list all active rules and skills files.
- **Arguments**:
  - `workspace_path` (optional, string): Custom path to the workspace root. Default is CWD.
- **Return Type**: `Dict[str, List[str]]` containing `workspace_rules`, `workspace_skills`, `global_rules`, and `global_skills`.

#### `read_customization`
- **Description**: Retrieve the full contents of a rule file or skill folder's `SKILL.md`.
- **Arguments**:
  - `type` (required, string): Either `'rule'` or `'skill'`.
  - `name` (required, string): Folder name of the skill. Ignored if `type == 'rule'`.
  - `workspace_path` (optional, string): Custom path to the workspace root.
  - `is_global` (optional, boolean): Set `True` to read from the global directory, `False` for workspace.
- **Return Type**: `string` (file contents).

#### `write_proposal`
- **Description**: Write a `learning_proposal.md` file to the workspace root. This is a mandatory safety step.
- **Arguments**:
  - `content` (required, string): The full markdown text of the proposal.
  - `workspace_path` (optional, string): Custom path to the workspace root.
  - `is_global` (optional, boolean): Set `True` to read from the global directory, `False` for workspace.
- **Return Type**: `string` (success message).

#### `apply_customization`
- **Description**: Save the rule or skill file to disk. (Must only be called after explicit user approval of a proposal).
- **Arguments**:
  - `type` (required, string): Either `'rule'` or `'skill'`.
  - `name` (required, string): Folder name of the skill. Ignored if `type == 'rule'`.
  - `content` (required, string): Complete file text contents to write (overwriting previous contents).
  - `workspace_path` (optional, string): Custom path to the workspace root.
  - `is_global` (optional, boolean): Set `True` to save globally, `False` to save in the workspace.
- **Return Type**: `string` (success message).

---

### C. Resources
Resources make active rules and skills available to the model's context.

-   **`rules://workspace`**:
    -   *Type*: Dynamic text resource.
    -   *Description*: Reads and merges the workspace `.cursorrules` and `.agents/AGENTS.md` contents.
-   **`rules://global`**:
    -   *Type*: Dynamic text resource.
    -   *Description*: Reads the global `~/.gemini/config/AGENTS.md`.
-   **`skills://workspace/list`**:
    -   *Type*: Dynamic text resource.
    -   *Description*: Lists names and descriptions of workspace skills.
-   **`skills://global/list`**:
    -   *Type*: Dynamic text resource.
    -   *Description*: Lists names and descriptions of global skills.

---

## 4. Operational Workflow (The `/learn` Protocol)

An agent executing `/learn` must follow this sequence:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Agent as AI Agent (Claude/Cursor)
    participant MCP as "andy" MCP Server
    participant FS as File System

    User->>Agent: Prompt: "Run learn prompt / workflow"
    Agent->>MCP: Prompt requested: learn()
    MCP-->>Agent: Returns learn workflow instructions
    Note over Agent: Step 1: Inspect conversation history for corrections/errors<br/>Step 2: Identify root cause & pivot fix
    Agent->>MCP: Tool call: list_customizations()
    MCP-->>Agent: List of existing rules/skills
    Note over Agent: Step 3: Formulate rule or skill additions/edits
    Agent->>MCP: Tool call: write_proposal(content)
    MCP->>FS: Writes learning_proposal.md
    MCP-->>Agent: Success confirmation
    Agent->>User: Displays proposal details, asks for confirmation to apply
    User->>Agent: "Yes / Approve"
    Agent->>MCP: Tool call: apply_customization(type, name, content, is_global)
    MCP->>FS: Overwrites/writes rule or skill file
    MCP-->>Agent: Success confirmation
    Agent->>User: "Changes successfully applied!"
```

---

## 5. Technical Stack & Execution Details

- **Language**: Python 3.13 (locked via `requires-python = ">=3.13,<3.14"` in PEP 723 metadata)
- **SDK**: `mcp` FastMCP wrapper (v1.0.0+)
- **Transport**: `stdio` (Standard Input/Output)
- **Dependency Management**: Standard Python inline script metadata (PEP 723) defining dependencies (`mcp`, `pydantic`). Running the file via `uv run` ensures on-the-fly sandbox installation of dependencies:
  ```bash
  uv run andy_learn_mcp.py
  ```
- **Error Handling**: Missing directories are automatically created when rules or skills are applied. Read tools catch `FileNotFoundError` and return clean, model-friendly error messages rather than crashing the stdio pipe.
