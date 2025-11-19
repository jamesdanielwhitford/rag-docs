# RAG Docs - Documentation RAG System with MCP Integration

A powerful documentation indexing and retrieval system that allows you to organize your documentation into separate areas (e.g., React docs, Svelte docs, Express docs) and query them through Claude Code using the Model Context Protocol (MCP).

## Features

- **Isolated Documentation Areas**: Keep different documentation sets separate (React, Svelte, Express, etc.)
- **Local Vector Database**: Uses ChromaDB for local, privacy-friendly document storage
- **Local Embeddings**: Uses sentence-transformers for embeddings (no API keys needed)
- **MCP Integration**: Connect seamlessly with Claude Code in VSCode
- **Multiple File Format Support**: Supports `.txt`, `.md`, `.py`, `.js`, `.ts`, `.pdf`, `.docx`, HTML, and many more
- **Smart Chunking**: Automatically splits documents into semantic chunks for better retrieval
- **CLI Management**: Easy-to-use command-line interface for managing your documentation

## Architecture

```
┌─────────────────────┐
│   Desktop Folders   │
│  (React, Svelte,    │
│   Express, etc.)    │
└──────────┬──────────┘
           │
           │ Index via CLI
           ▼
┌─────────────────────┐
│   RAG Docs System   │
│  ┌───────────────┐  │
│  │  ChromaDB     │  │
│  │  (Collections)│  │
│  │  - react      │  │
│  │  - svelte     │  │
│  │  - express    │  │
│  └───────────────┘  │
└──────────┬──────────┘
           │
           │ MCP Protocol
           ▼
┌─────────────────────┐
│  Claude Code (VSCode)│
│                     │
│  Query specific or  │
│  multiple areas     │
└─────────────────────┘
```

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd rag-docs
```

### 2. Create a Virtual Environment (Recommended)

```bash
python -m venv venv

# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- ChromaDB (vector database)
- sentence-transformers (for embeddings)
- MCP server libraries
- Document processing libraries (PDF, DOCX, etc.)
- CLI utilities (click, rich)

**Note**: The first time you run the application, it will download the sentence-transformers model (~80MB). This is a one-time download and happens automatically.

## Quick Start

### Step 1: Add Documentation Folders

Add your documentation folders to the system. Each folder becomes a separate "area":

```bash
# Add React documentation
python cli.py add react ~/Documents/react-docs --description "React official documentation" --index

# Add Svelte documentation
python cli.py add svelte ~/Documents/svelte-docs --description "Svelte framework docs" --index

# Add Express documentation
python cli.py add express ~/Documents/express-docs --description "Express.js API documentation" --index
```

The `--index` flag automatically indexes the folder after adding it.

### Step 2: Verify Your Areas

```bash
python cli.py list
```

This shows all your configured documentation areas and how many documents are indexed in each.

### Step 3: Test Querying (Optional)

Test querying directly from the CLI:

```bash
python cli.py query react "How do I use hooks?"
python cli.py query svelte "reactive statements"
```

### Step 4: Configure MCP in Claude Code

1. Create or edit your MCP settings file for Claude Code:

**On Mac/Linux**: `~/.config/claude/claude_desktop_config.json`
**On Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

2. Add the RAG Docs MCP server:

```json
{
  "mcpServers": {
    "rag-docs": {
      "command": "python",
      "args": [
        "/absolute/path/to/rag-docs/src/mcp_server/server.py"
      ],
      "env": {
        "PYTHONPATH": "/absolute/path/to/rag-docs"
      }
    }
  }
}
```

**Important**: Replace `/absolute/path/to/rag-docs` with the actual absolute path to your rag-docs directory.

3. If using a virtual environment, use the Python from your venv:

```json
{
  "mcpServers": {
    "rag-docs": {
      "command": "/absolute/path/to/rag-docs/venv/bin/python",
      "args": [
        "/absolute/path/to/rag-docs/src/mcp_server/server.py"
      ]
    }
  }
}
```

4. Restart Claude Code/VSCode

### Step 5: Use in Claude Code

Once configured, Claude Code will have access to three new MCP tools:

1. **list_areas**: See all available documentation areas
2. **get_area_info**: Get details about a specific area
3. **query_docs**: Search documentation in one or more areas

Example interactions:

```
You: What documentation areas do I have?
Claude: [Uses list_areas tool] You have React, Svelte, and Express documentation indexed.

You: How do I create a reactive component in Svelte?
Claude: [Uses query_docs with areas: ["svelte"]] Based on your Svelte documentation...

You: Compare how hooks work in React vs reactive statements in Svelte
Claude: [Uses query_docs with areas: ["react", "svelte"]] ...
```

## CLI Commands

### Add a New Area

```bash
python cli.py add <name> <path> [--description "..."] [--index]
```

Example:
```bash
python cli.py add typescript ~/docs/typescript --description "TypeScript documentation" --index
```

### Index or Re-index an Area

```bash
python cli.py index <name> [--force]
```

Example:
```bash
python cli.py index react --force  # Re-index even if already indexed
```

### List All Areas

```bash
python cli.py list
```

### Remove an Area

```bash
python cli.py remove <name>
```

### Query an Area

```bash
python cli.py query <name> "your query here" [--max-results 10]
```

Example:
```bash
python cli.py query react "useState hook" --max-results 5
```

### System Information

```bash
python cli.py info
```

## Advanced Usage

### Excluding Files During Indexing

You can exclude certain patterns when indexing:

```bash
python cli.py add myproject ~/code/myproject --index --exclude "*/node_modules/*" --exclude "*/dist/*" --exclude "*.test.js"
```

### Querying Multiple Areas from CLI

While the CLI only queries one area at a time, the MCP server can query multiple areas simultaneously. This is the recommended way to compare documentation across different frameworks.

### Updating Documentation

When your documentation changes:

```bash
python cli.py index <area-name> --force
```

This will re-index the entire folder with the latest content.

## Supported File Types

The system automatically processes these file types:

**Code**: `.py`, `.js`, `.ts`, `.jsx`, `.tsx`, `.java`, `.cpp`, `.c`, `.h`, `.cs`, `.go`, `.rs`, `.rb`, `.php`, `.swift`, `.kt`, `.scala`, `.lua`, `.pl`, `.r`

**Markup**: `.txt`, `.md`, `.html`, `.xml`, `.json`, `.yaml`, `.yml`

**Documents**: `.pdf`, `.docx`, `.doc`

**Scripts**: `.sh`, `.bash`, `.sql`

## Configuration

### Configuration File

The system stores configuration in `config.json`:

```json
{
  "db_path": "chroma_db",
  "areas": {
    "react": {
      "name": "react",
      "path": "/home/user/docs/react",
      "description": "React documentation",
      "collection_name": "react"
    }
  }
}
```

### Database Location

By default, the vector database is stored in `./chroma_db/`. This contains all your indexed documents and embeddings.

### Changing Chunk Size

Edit `src/ingestion/document_processor.py` and modify the `DocumentProcessor` initialization:

```python
def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
```

- `chunk_size`: Maximum characters per chunk (default: 1000)
- `chunk_overlap`: Overlapping characters between chunks (default: 200)

## Troubleshooting

### "ModuleNotFoundError: No module named 'mcp'"

Make sure you've installed all requirements:
```bash
pip install -r requirements.txt
```

### "Area already exists"

If you want to re-add an area, first remove it:
```bash
python cli.py remove <area-name>
python cli.py add <area-name> <path> --index
```

### MCP Server Not Showing in Claude Code

1. Check that the paths in `claude_desktop_config.json` are absolute paths
2. Restart Claude Code completely
3. Check the Claude Code logs for errors
4. Verify Python is in your PATH or use absolute path to python executable

### Embedding Model Download Fails

The sentence-transformers model requires an internet connection for first-time download. If behind a proxy:

```bash
export HTTP_PROXY=your-proxy
export HTTPS_PROXY=your-proxy
```

### Low Query Quality

- Try re-indexing with smaller chunk sizes for more granular retrieval
- Ensure your documentation is well-formatted (clean text)
- Increase `max_results` to get more context

## Performance Tips

1. **Exclude unnecessary files**: Use `--exclude` patterns to skip `node_modules`, build artifacts, etc.
2. **Chunk size**: Smaller chunks (500-800) give more precise results but more storage overhead
3. **Index incrementally**: Add areas one at a time for large documentation sets
4. **SSD storage**: Store `chroma_db/` on SSD for faster queries

## Use Cases

### For Learning New Frameworks

```bash
python cli.py add vue ~/docs/vue-docs --index
python cli.py add nuxt ~/docs/nuxt-docs --index
```

Then in Claude Code: "Compare Vue's composition API with React hooks"

### For Project Documentation

```bash
python cli.py add myapp ~/projects/myapp/docs --index
```

Then in Claude Code: "How does the authentication flow work in myapp?"

### For API References

```bash
python cli.py add stripe-api ~/docs/stripe --index
python cli.py add openai-api ~/docs/openai --index
```

Then in Claude Code: "Show me how to create a payment intent in Stripe"

## Architecture Details

### Vector Store

- **Database**: ChromaDB (persistent, local)
- **Embeddings**: all-MiniLM-L6-v2 (384-dimensional vectors)
- **Distance Metric**: Cosine similarity
- **Storage**: Each area gets its own collection

### Document Processing

1. **File Discovery**: Recursively finds supported file types
2. **Text Extraction**: Different extractors for PDF, DOCX, HTML, plain text
3. **Chunking**: Smart chunking with overlap for context
4. **Embedding**: Batch embedding generation
5. **Storage**: Stored in ChromaDB with metadata

### MCP Protocol

The MCP server exposes three tools that Claude Code can use:
- **list_areas**: Returns JSON with all areas
- **get_area_info**: Returns details about a specific area
- **query_docs**: Performs semantic search and returns relevant chunks

## Contributing

Feel free to open issues or submit pull requests!

## License

MIT License - see LICENSE file for details

## FAQ

**Q: Do I need any API keys?**
A: No! Everything runs locally. No OpenAI, Pinecone, or other cloud service needed.

**Q: Can I use cloud vector databases instead?**
A: Yes, you can modify `src/database/vector_store.py` to use Pinecone, Weaviate, or other providers.

**Q: How much disk space does it use?**
A: Depends on your docs. Roughly 1-2MB per 1000 pages of documentation.

**Q: Can I use this with other LLMs?**
A: The MCP server works with any MCP-compatible client, not just Claude Code.

**Q: Is my data private?**
A: Yes! Everything runs locally on your machine. No data is sent to external services.

## Roadmap

- [ ] Web UI for managing areas
- [ ] Incremental indexing (only index changed files)
- [ ] Support for more file types
- [ ] Multi-language documentation support
- [ ] Export/import area configurations
- [ ] Docker containerization
- [ ] Semantic caching for faster queries

---

**Happy Documenting! 📚✨**
