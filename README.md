# Antigravity Learn MCP Server (`agy`)

A Model Context Protocol (MCP) server that mimics the Google Antigravity TUI slash command `/learn` for external agent harnesses like **Cursor** and **Claude Code (Claude CLI)**.

It allows agents to inspect their own history, propose new rules or skills, and automatically write/update configurations under `.cursorrules`, `.agents/AGENTS.md`, or globally in `~/.gemini/config/`.

---

## Features

- **Prompt (`learn`)**: A guide that walks the LLM through the learn workflow (analyzing history, classifying rules/skills, proposing, and applying).
- **Tools**:
  - `list_customizations`: Lists workspace and global rules and skills.
  - `read_customization`: Reads any rule or skill file.
  - `write_proposal`: Writes a draft `learning_proposal.md` for user review.
  - `apply_customization`: Persists the rule or skill to disk.
- **Resources**:
  - `rules://workspace`: Exposes local `.cursorrules` and `.agents/AGENTS.md` rules.
  - `rules://global`: Exposes global `~/.gemini/config/AGENTS.md` rules.
  - `skills://workspace/list`: Summarizes local workspace skills.
  - `skills://global/list`: Summarizes global skills.

---

## Installation & Configuration

### 1. Prerequisites
Ensure you have `uv` (a fast Python package manager) installed:
```bash
brew install uv
```

### 2. Claude Code (Claude CLI)
Register the server (run from the project root, or substitute the absolute path to `agy_learn_mcp.py`):
```bash
claude mcp add agy --scope user -- uv run "$(pwd)/agy_learn_mcp.py"
```
You can verify it with:
```bash
claude mcp list
```

### 3. Cursor
A workspace configuration has been written to [`.cursor/mcp.json`](file://./.cursor/mcp.json). Cursor automatically loads this server when opening this project folder.

To add this server **globally** in Cursor:
1. Open Cursor Settings (**Cmd + ,**).
2. Go to **Models** > **MCP**.
3. Click **+ Add New MCP Server**.
4. Configure it:
   - **Name**: `agy`
   - **Type**: `command`
   - **Command**: `uv run /absolute/path/to/agy_learn_mcp.py`

---

## How to Trigger the `/learn` Workflow

### In Claude Code
Type the following in your Claude prompt:
```text
Use the learn prompt to analyze this session and persist any rules or skills.
```
Claude will:
1. Load the `learn` prompt instructions.
2. Scan the current terminal session for corrections/successes.
3. List existing customizations to prevent duplicates.
4. Call `write_proposal` to write a draft `learning_proposal.md` to your workspace root.
5. Present the draft in chat and ask for your approval.
6. Once you say "yes", call `apply_customization` to save it.

### In Cursor Chat
1. In the chat input, type `@` and select **Prompts** (if available) or simply tell the model:
   ```text
   Run the agy prompt to extract and save lessons from our recent work.
   ```
2. The agent will read its context, write `learning_proposal.md` for your review, and wait for your confirmation to save the files.
