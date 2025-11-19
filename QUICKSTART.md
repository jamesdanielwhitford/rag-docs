# Quick Start Guide

Get up and running with RAG Docs in 5 minutes!

## 1. Install

### Linux/Mac:
```bash
./setup.sh
source venv/bin/activate
```

### Windows:
```cmd
setup.bat
venv\Scripts\activate
```

## 2. Add Your First Documentation

```bash
# Example: Add React documentation from your desktop
python cli.py add react ~/Desktop/react-docs --index

# Example: Add Svelte documentation
python cli.py add svelte ~/Desktop/svelte-docs --index
```

## 3. Verify

```bash
python cli.py list
```

You should see your areas listed with document counts.

## 4. Test Query (Optional)

```bash
python cli.py query react "How do I use hooks?"
```

## 5. Configure Claude Code

1. Find your project path:
```bash
pwd
```

2. Edit Claude Code MCP config:
   - **Mac/Linux**: `~/.config/claude/claude_desktop_config.json`
   - **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

3. Add this configuration (replace `YOUR_PROJECT_PATH`):

```json
{
  "mcpServers": {
    "rag-docs": {
      "command": "YOUR_PROJECT_PATH/venv/bin/python",
      "args": [
        "YOUR_PROJECT_PATH/src/mcp_server/server.py"
      ]
    }
  }
}
```

**Windows users**: Use `YOUR_PROJECT_PATH\venv\Scripts\python.exe` and backslashes

4. Restart Claude Code

## 6. Use in Claude Code

Open Claude Code and try:

```
You: What documentation areas do I have?
```

Claude will use the MCP tools to show your available documentation!

```
You: How do I create a component in React?
```

Claude will query your React documentation and provide answers!

## Common Commands

```bash
# Add a new area
python cli.py add <name> <path> --index

# List all areas
python cli.py list

# Re-index an area
python cli.py index <name> --force

# Query an area
python cli.py query <name> "your question"

# Remove an area
python cli.py remove <name>

# System info
python cli.py info
```

## Troubleshooting

**Problem**: `ModuleNotFoundError`
**Solution**: Make sure you activated the virtual environment

**Problem**: MCP server not appearing in Claude Code
**Solution**:
1. Use absolute paths in config
2. Restart Claude Code completely
3. Check paths are correct

**Problem**: No results when querying
**Solution**: Make sure you used `--index` when adding the area

## Next Steps

- Read the full [README.md](README.md) for advanced features
- Add more documentation areas
- Experiment with querying multiple areas at once in Claude Code

## Need Help?

Check the [README.md](README.md) for detailed documentation!
