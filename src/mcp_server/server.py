"""MCP Server for RAG document retrieval."""
import sys
import json
from typing import Any
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp import types

from src.config import Config
from src.database import VectorStore


class RAGMCPServer:
    """MCP Server for RAG document retrieval."""

    def __init__(self, config_path: str = "config.json"):
        """Initialize the RAG MCP Server."""
        self.config = Config(config_path)
        self.vector_store = VectorStore(str(self.config.db_path))
        self.server = Server("rag-docs-server")

        # Register handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register MCP handlers."""

        @self.server.list_tools()
        async def handle_list_tools() -> list[types.Tool]:
            """List available tools."""
            return [
                types.Tool(
                    name="query_docs",
                    description=(
                        "Query documentation from specific area(s). "
                        "Returns relevant document chunks based on semantic similarity. "
                        "You can query a single area or multiple areas at once."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The question or query to search for in the documentation"
                            },
                            "areas": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": (
                                    "List of area names to search in (e.g., ['react', 'typescript']). "
                                    "Use list_areas to see available areas."
                                )
                            },
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum number of results to return per area (default: 3)",
                                "default": 3
                            }
                        },
                        "required": ["query", "areas"]
                    }
                ),
                types.Tool(
                    name="list_areas",
                    description=(
                        "List all available documentation areas/collections. "
                        "Returns the names and descriptions of all indexed documentation folders."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                types.Tool(
                    name="get_area_info",
                    description=(
                        "Get detailed information about a specific documentation area, "
                        "including path, description, and number of indexed documents."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "area_name": {
                                "type": "string",
                                "description": "Name of the area to get information about"
                            }
                        },
                        "required": ["area_name"]
                    }
                )
            ]

        @self.server.call_tool()
        async def handle_call_tool(
            name: str, arguments: dict[str, Any] | None
        ) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
            """Handle tool calls."""
            try:
                if name == "query_docs":
                    return await self._handle_query_docs(arguments or {})
                elif name == "list_areas":
                    return await self._handle_list_areas(arguments or {})
                elif name == "get_area_info":
                    return await self._handle_get_area_info(arguments or {})
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(
                    type="text",
                    text=f"Error: {str(e)}"
                )]

    async def _handle_query_docs(self, arguments: dict[str, Any]) -> list[types.TextContent]:
        """Handle query_docs tool call."""
        query = arguments.get("query")
        area_names = arguments.get("areas", [])
        max_results = arguments.get("max_results", 3)

        if not query:
            return [types.TextContent(
                type="text",
                text="Error: 'query' parameter is required"
            )]

        if not area_names:
            return [types.TextContent(
                type="text",
                text="Error: 'areas' parameter is required and must contain at least one area name"
            )]

        # Validate areas exist
        valid_areas = []
        invalid_areas = []
        for area_name in area_names:
            area = self.config.get_area(area_name)
            if area:
                valid_areas.append(area)
            else:
                invalid_areas.append(area_name)

        if invalid_areas:
            available_areas = [area.name for area in self.config.list_areas()]
            return [types.TextContent(
                type="text",
                text=(
                    f"Error: Invalid area(s): {', '.join(invalid_areas)}\n"
                    f"Available areas: {', '.join(available_areas) if available_areas else 'None'}"
                )
            )]

        # Query the collections
        collection_names = [area.collection_name for area in valid_areas]

        if len(collection_names) == 1:
            results = self.vector_store.query(
                collection_names[0],
                query,
                n_results=max_results
            )

            # Format single collection results
            formatted_results = {
                "area": valid_areas[0].name,
                "results": [
                    {
                        "content": doc,
                        "metadata": meta,
                        "relevance_score": 1 - dist
                    }
                    for doc, meta, dist in zip(
                        results["documents"],
                        results["metadatas"],
                        results["distances"]
                    )
                ]
            }
        else:
            results = self.vector_store.query_multiple_collections(
                collection_names,
                query,
                n_results_per_collection=max_results
            )

            # Group by collection
            collection_map = {area.collection_name: area.name for area in valid_areas}
            grouped_results = {}

            for doc, meta, dist, coll in zip(
                results["documents"],
                results["metadatas"],
                results["distances"],
                results["collections"]
            ):
                area_name = collection_map.get(coll, coll)
                if area_name not in grouped_results:
                    grouped_results[area_name] = []

                grouped_results[area_name].append({
                    "content": doc,
                    "metadata": meta,
                    "relevance_score": 1 - dist
                })

            formatted_results = {
                "areas": list(grouped_results.keys()),
                "results_by_area": grouped_results
            }

        # Format response
        response_text = f"# Query Results for: {query}\n\n"
        response_text += f"Searched in areas: {', '.join(area_names)}\n\n"

        if len(collection_names) == 1:
            response_text += f"## Results from {formatted_results['area']}:\n\n"
            for i, result in enumerate(formatted_results['results'], 1):
                response_text += f"### Result {i} (Relevance: {result['relevance_score']:.2f})\n"
                response_text += f"**Source:** {result['metadata'].get('source', 'Unknown')}\n\n"
                response_text += f"{result['content']}\n\n"
                response_text += "---\n\n"
        else:
            for area_name, area_results in formatted_results['results_by_area'].items():
                response_text += f"## Results from {area_name}:\n\n"
                for i, result in enumerate(area_results, 1):
                    response_text += f"### Result {i} (Relevance: {result['relevance_score']:.2f})\n"
                    response_text += f"**Source:** {result['metadata'].get('source', 'Unknown')}\n\n"
                    response_text += f"{result['content']}\n\n"
                    response_text += "---\n\n"

        return [types.TextContent(type="text", text=response_text)]

    async def _handle_list_areas(self, arguments: dict[str, Any]) -> list[types.TextContent]:
        """Handle list_areas tool call."""
        areas = self.config.list_areas()

        if not areas:
            return [types.TextContent(
                type="text",
                text="No documentation areas configured. Use the CLI to add folders."
            )]

        response_text = "# Available Documentation Areas\n\n"

        for area in areas:
            doc_count = self.vector_store.get_collection_count(area.collection_name)
            response_text += f"## {area.name}\n"
            response_text += f"- **Path:** {area.path}\n"
            response_text += f"- **Collection:** {area.collection_name}\n"
            response_text += f"- **Documents:** {doc_count} chunks\n"

            if area.description:
                response_text += f"- **Description:** {area.description}\n"

            response_text += "\n"

        return [types.TextContent(type="text", text=response_text)]

    async def _handle_get_area_info(self, arguments: dict[str, Any]) -> list[types.TextContent]:
        """Handle get_area_info tool call."""
        area_name = arguments.get("area_name")

        if not area_name:
            return [types.TextContent(
                type="text",
                text="Error: 'area_name' parameter is required"
            )]

        area = self.config.get_area(area_name)

        if not area:
            available_areas = [a.name for a in self.config.list_areas()]
            return [types.TextContent(
                type="text",
                text=(
                    f"Error: Area '{area_name}' not found\n"
                    f"Available areas: {', '.join(available_areas) if available_areas else 'None'}"
                )
            )]

        doc_count = self.vector_store.get_collection_count(area.collection_name)

        response_text = f"# Area Information: {area.name}\n\n"
        response_text += f"- **Path:** {area.path}\n"
        response_text += f"- **Collection Name:** {area.collection_name}\n"
        response_text += f"- **Indexed Documents:** {doc_count} chunks\n"

        if area.description:
            response_text += f"- **Description:** {area.description}\n"

        return [types.TextContent(type="text", text=response_text)]

    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="rag-docs-server",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )


def main():
    """Main entry point for the MCP server."""
    import asyncio

    server = RAGMCPServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
