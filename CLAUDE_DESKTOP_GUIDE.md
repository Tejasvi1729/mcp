# Run the project from Claude Desktop

This guide connects the three local MCP servers to Claude Desktop on Windows and explains how to use the current project. It assumes the repository is at:

```text
C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp
```

If you move the repository or virtual environment, update the paths in Claude Desktop's config.

## What Claude Desktop can operate

After setup, Claude Desktop can call these local tools:

- **Web Research MCP** — Exa web search and English Wikipedia search/article retrieval.
- **Project RAG MCP** — ingest local files, search indexed knowledge, remove indexed records, and start/stop the local Qdrant container.
- **Project Orchestration MCP** — assess a task and save/update a work plan in SQLite.

The orchestration MCP does not start Claude chats or subagents. Its current skill is written for Claude Code's native subagents. In Claude Desktop, use the plan tracker as a checklist and do the research and synthesis in the Desktop conversation, or switch to Claude Code when you need actual subagent execution. The MCP servers do not automatically pass web results into RAG; save research output as a local file, then ingest that file.

## 1. Install the Python dependencies

Open PowerShell and run:

```powershell
Set-Location 'C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp'
if (-not (Test-Path '.\.venv\Scripts\python.exe')) { py -3.14 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r RAG\requirements.txt -r MCPs\RAGMCP\requirements.txt -r MCPs\WebResearchMCP\requirements.txt -r MCPs\OrchestrationMCP\requirements.txt
```

The project uses one Python environment for all three servers. Docker Desktop must be installed and running before you call a RAG tool. The first embedding operation may download the configured FastEmbed model.

## 2. Set the Exa key and Wikipedia contact identity

Set the Exa API key as a Windows user environment variable. The key is not placed in the repository or in the Claude config:

```powershell
[Environment]::SetEnvironmentVariable('EXA_API_KEY', 'paste-your-key-here', 'User')
```

Set a real contact email for the Wikipedia User-Agent:

```powershell
[Environment]::SetEnvironmentVariable('WIKIPEDIA_CONTACT_EMAIL', 'you@example.org', 'User')
```

Close Claude Desktop completely and reopen it after changing user environment variables so its MCP processes inherit the new values. These commands store the values in your Windows user profile; do not commit credentials. In a newly opened PowerShell window, check whether the key is available without printing it:

```powershell
if ($env:EXA_API_KEY) { 'EXA_API_KEY is available in this PowerShell session' } else { 'Open a new session or set EXA_API_KEY' }
```

## 3. Add the servers to Claude Desktop

Open Claude Desktop's local MCP configuration. In current versions, use **Settings → Developer → Edit Config** (some versions expose local server management under **Settings → Extensions/Developer**). The config file is normally:

```text
%APPDATA%\Claude\claude_desktop_config.json
```

Merge the following `mcpServers` entries into the existing JSON object; keep any other server entries already present. Use valid JSON with backslashes doubled as shown. The launcher script takes an absolute path, so the servers do not depend on Claude Desktop's current working directory.

```json
{
  "mcpServers": {
    "web-research": {
      "command": "C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\MCPs\\claude_desktop_launcher.py", "web-research"]
    },
    "project-rag": {
      "command": "C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\MCPs\\claude_desktop_launcher.py", "project-rag"],
      "env": {
        "RAG_ALLOWED_ROOTS": "C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp"
      }
    },
    "project-orchestration": {
      "command": "C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp\\MCPs\\claude_desktop_launcher.py", "project-orchestration"]
    }
  }
}
```

If Claude Desktop does not inherit your Windows `EXA_API_KEY`, add it to the `env` object for `web-research` in this config as a temporary fallback. That stores the key in a plaintext local JSON file, so protect the file and never commit it. The Windows user environment variable is preferred.

`RAG_ALLOWED_ROOTS` limits which local files the RAG server can read. To allow a separate uploads folder, append it with a semicolon, for example `C:\\Users\\bajaj\\Documents\\MCPUploads;C:\\Users\\bajaj\\OneDrive\\Documents\\ChatGPT\\MCP\\mcp`. Grant access only to directories you intend to index.

Save the config, then fully quit and reopen Claude Desktop. In a conversation, open the **+ / Connectors** menu and confirm the three project servers and their tools are available. Accept each tool approval prompt when you want Claude to call it.

## 4. Use the project in a Desktop conversation

Start with a short instruction that names the tools and workflow you want. For example:

> Use the Web Research MCP to research current options for a December trip to Jibhi and Shoja. Search the web and Wikipedia where useful. Keep source URLs beside factual claims, distinguish verified facts from estimates, and tell me which sources I should save for our project knowledge base.

The tools return evidence; Claude Desktop writes the synthesis. Web search results are not automatically indexed in RAG. To add sources to the knowledge base:

1. Ask Claude for a source-notes document with a title, date checked, source URLs, and the excerpts/facts to retain.
2. Save that document under the repository or another folder included in `RAG_ALLOWED_ROOTS`.
3. Ask Claude to call `ingest_file` with the saved file path, or `ingest_path` for a folder.
4. Ask `search_knowledge` questions later. Request source paths/sections with the answer so the evidence remains traceable.

For existing project files, try:

> Initialize RAG, ingest the documents in `C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp\docs` recursively, then answer my question using `search_knowledge`. Cite the returned source paths and sections. If the folder does not exist, ask me for the correct path.

For a larger task, use `assess_task` or `create_work_plan`, review its suggested workstreams, and track progress with `update_work_item`. In Desktop, those records are a manual checklist. The present orchestration MCP does not dispatch the work to parallel agents.

To free Docker resources after RAG use, call `stop_qdrant`. The named Qdrant data volume is preserved; the next RAG call starts the container again.

## 5. Skills and subagents

The repository's `skills/` folder is the source of project workflow instructions; Claude Desktop does not automatically load files from that folder just because the repository is configured as an MCP project. Claude currently supports uploading custom skill ZIP files from **Customize → Skills → Add/Create skill → Upload a skill**. To upload the web-research skill, zip the skill directory so `web-research/SKILL.md` is at the top level of the archive:

```powershell
Set-Location 'C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp\skills'
Compress-Archive -Path '.\web-research' -DestinationPath "$env:TEMP\web-research-skill.zip" -Force
```

Upload the ZIP in Claude's Skills settings and enable it. The skill only guides Claude; the Web Research MCP still needs to be configured above. The orchestration skill is specific to Claude Code's native subagent workflow and should be used there. For Claude Code, open this repository as the project and use its configured native subagent support alongside the orchestration MCP.

## Troubleshooting and logs

- **A server is unavailable:** confirm the interpreter and launcher paths exist, the merged config is valid JSON, and Claude Desktop was fully restarted.
- **Exa reports a missing key:** confirm the Windows user variable is set, restart Desktop, or add the key to that server's local `env` config as described above.
- **Wikipedia rejects requests:** set `WIKIPEDIA_CONTACT_EMAIL` to a valid contact identity and restart the server.
- **RAG reports a path is outside its allowed roots:** add the source directory to `RAG_ALLOWED_ROOTS` and restart Desktop. A host attachment must be a real path visible to the local process.
- **RAG cannot connect:** open Docker Desktop, wait for its engine to become ready, then call `initialize_rag` again.
- **Inspect server diagnostics:** Claude Desktop stores local logs under `%APPDATA%\Claude\logs`; look for `mcp-server-web-research.log`, `mcp-server-project-rag.log`, and `mcp-server-project-orchestration.log` (names can vary by Desktop version). The servers write diagnostics to stderr, leaving stdout available for MCP protocol messages. Set `MCP_LOG_LEVEL=DEBUG` in the relevant server's `env` config and restart to enable more detailed SDK/server logs.

## References

- [Claude Desktop local MCP setup and troubleshooting](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
- [Claude skills: upload and use custom skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- [Claude Code subagents and project skills](https://support.claude.com/en/articles/14554000-claude-code-power-user-tips)
