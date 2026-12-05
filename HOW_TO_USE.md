# How to Use the MCP Business Workflow Kit

This guide explains how to connect this repository to Claude Desktop and use its MCP tools for project knowledge, web research, and work planning.

## What is available

After configuration, Claude Desktop can connect to three local MCP servers:

- **Web Research MCP:** searches the web with Exa and searches or retrieves English Wikipedia pages. It returns evidence and source links; Claude writes the synthesis.
- **Project RAG MCP:** indexes files that are accessible on this computer and searches the resulting local knowledge base. It uses Qdrant in Docker Desktop.
- **Project Orchestration MCP:** suggests workstreams and saves work-plan status in a local database. It does not run agents.

The MCP servers run on your computer as child processes of Claude Desktop. The repository skills are separate instructions; they do not connect the MCPs by themselves.

## 1. Prepare the computer

Open PowerShell and install the dependencies into the repository's virtual environment:

```powershell
Set-Location 'C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp'
if (-not (Test-Path '.\.venv\Scripts\python.exe')) { py -3.14 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r RAG\requirements.txt -r MCPs\RAGMCP\requirements.txt -r MCPs\WebResearchMCP\requirements.txt -r MCPs\OrchestrationMCP\requirements.txt
```

Change the path if you keep the repository elsewhere. Docker Desktop must be installed and running before using RAG. The first embedding operation may download the FastEmbed model.

### Configure provider identity and credentials

Save the Exa API key as a Windows user environment variable:

```powershell
[Environment]::SetEnvironmentVariable('EXA_API_KEY', 'your-actual-key', 'User')
[Environment]::SetEnvironmentVariable('WIKIPEDIA_CONTACT_EMAIL', 'you@example.org', 'User')
```

Replace both values with your actual credentials/contact information. Do not put the Exa key in the repository. Fully quit and reopen Claude Desktop after setting user environment variables so the MCP processes inherit them.

## 2. Connect the MCP servers to Claude Desktop

Open Claude Desktop's local MCP configuration, normally:

```text
%APPDATA%\Claude\claude_desktop_config.json
```

Depending on the Desktop version, local server management is available under **Settings → Desktop app → Manage → Extensions**, or **Settings → Developer**. The current Anthropic instructions describe both the Desktop extension flow and local MCP server troubleshooting: [Claude Desktop local MCP setup](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop).

Merge these entries into the existing `mcpServers` object. Keep any servers you already have configured. The launcher uses absolute paths, so no working-directory setting is needed.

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

If the repository is in a different location, update both the Python executable and launcher paths. `RAG_ALLOWED_ROOTS` limits what local files RAG may access. Add another allowed directory with a semicolon between paths, for example:

```text
C:\Users\bajaj\Documents\MCPUploads;C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp
```

Restart Claude Desktop after saving the config. Open a conversation and select **+ → Connectors** to confirm that the three servers and their tools appear. Approve a tool call when Claude asks.

If Exa reports that its key is missing, first check the Windows user environment variable and restart Desktop. As a fallback, add `EXA_API_KEY` to the Web Research server's `env` object in the config. That stores the key in a plaintext local JSON file; protect that file and do not commit it.

## 3. Start using project knowledge (RAG)

On first use, ask Claude to initialize RAG and ingest the repository. The configured allowed root is the repository folder. RAG skips common generated/dependency directories such as `.git` and `.venv`.

Example:

> Initialize RAG and ingest `C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp` recursively. Then answer my question using `search_knowledge`. Cite the source paths and sections you used.

You can also ingest a particular document, such as `PROJECT_CONTEXT.md`, with `ingest_file`. Use `search_knowledge` to retrieve evidence later. Ask Claude to cite returned source paths and sections so you can trace answers to project material.

Only paths inside `RAG_ALLOWED_ROOTS` are accepted. If a file attachment is not available as a local path to the MCP process, save it to an allowed folder first and ingest that saved file.

## 4. Research the web and preserve sources

Ask Claude to use Web Research MCP for current web information and Wikipedia when useful. Request source links with claims and ask it to flag uncertainty.

Example:

> Research current options for a December trip to Jibhi and Shoja using the Web Research MCP. Keep source URLs beside factual claims, distinguish confirmed facts from estimates, and summarize what is worth retaining for our knowledge base.

Web Research returns source evidence; Claude produces the answer. Search results are **not automatically added to RAG**. To retain them:

1. Ask Claude to prepare a Markdown source-notes document with a title, date checked, findings, and source URLs.
2. Save it in the repository or another folder included in `RAG_ALLOWED_ROOTS`.
3. Ask Claude to call `ingest_file` on the saved document.
4. Use `search_knowledge` to retrieve those notes in a later conversation.

Exa usage is deliberately bounded: the current defaults allow up to 5 Exa HTTP attempts per server process and 30 attempts in the shared local rolling window. Cached repeats do not make another provider call. Keep requests focused; provider limits and prices are controlled by the provider account.

## 5. Use the work planner

For a task with separate workstreams, ask Claude to call `assess_task` or `create_work_plan`. Review the suggested work items, then use `update_work_item`, `get_work_plan`, and `close_work_plan` to track them.

The planner is a deterministic keyword heuristic, so its suggestions are advisory. It persists plans locally but does not create or manage Claude chats or subagents. In Claude Desktop, use the work plan as a checklist and complete the work in the conversation. The repository's orchestration skill is intended for Claude Code's native subagent workflow.

## 6. Skills

Claude Desktop does not automatically load the repository's `skills/` files just because the MCP servers are configured. You can upload the web-research skill as a custom skill ZIP through **Customize → Skills → + → Create skill → Upload a skill**. Anthropic's current upload guide is [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

To create the ZIP with the required top-level skill folder:

```powershell
Set-Location 'C:\Users\bajaj\OneDrive\Documents\ChatGPT\MCP\mcp\skills'
Compress-Archive -Path '.\web-research' -DestinationPath "$env:TEMP\web-research-skill.zip" -Force
```

Upload and enable the ZIP in Claude's Skills settings. The skill only guides Claude's research behavior; the Web Research MCP must still be connected separately. The orchestration skill is for Claude Code and native subagents.

## 7. RAG and Qdrant lifecycle

The first RAG tool call starts Qdrant in Docker if it is not running and checks the collection/indexes. Call `stop_qdrant` when you are done if you want to free Docker resources. This stops the container but preserves its `qdrant_data` volume; the next RAG call starts it again.

## Logs and troubleshooting

Claude Desktop stores local MCP server logs under:

```text
%APPDATA%\Claude\logs
```

Look for `mcp-server-web-research.log`, `mcp-server-project-rag.log`, and `mcp-server-project-orchestration.log`; names can vary by Desktop version. If you start a server manually from PowerShell, its logs appear in that window. MCP diagnostics use stderr so they do not interfere with protocol messages on stdout.

- **Server not listed:** check config JSON syntax and the Python/launcher paths, then restart Desktop.
- **Exa key missing:** check that the Windows user variable is available to newly launched apps, then fully restart Desktop.
- **Wikipedia request fails:** configure a real `WIKIPEDIA_CONTACT_EMAIL` and restart Desktop.
- **RAG rejects a path:** add its parent directory to `RAG_ALLOWED_ROOTS` and restart Desktop.
- **RAG cannot connect:** start Docker Desktop, wait for its engine to be ready, and call `initialize_rag` again.
- **Need more diagnostics:** set `MCP_LOG_LEVEL` to `DEBUG` in a server's `env` config and restart it. Logs include stack frames but omit tool arguments and exception text.

For component architecture and implementation details, see [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) and the component documents listed in [`README.md`](README.md).
