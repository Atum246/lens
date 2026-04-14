"""
🔌 MCP Server — Model Context Protocol integration
Works with OpenClaw, Claude, Cursor, and any MCP-compatible agent
"""

import json
import sys
from typing import Any, Dict, List, Optional

from lens.core.engine import Lens


class MCPServer:
    """
    Model Context Protocol server for Lens.

    Provides MCP tools:
    - lens_search: Search the web
    - lens_extract: Extract content from a URL
    - lens_research: Deep research
    - lens_check_link: Check if a URL is alive
    - lens_metadata: Extract metadata from a URL
    - lens_summarize: Summarize text
    """

    def __init__(self, lens: Optional[Lens] = None):
        self.lens = lens or Lens()
        self.tools = self._define_tools()

    def _define_tools(self) -> List[Dict[str, Any]]:
        """Define MCP tools"""
        return [
            {
                "name": "lens_search",
                "description": "🔍 Search the web using multiple engines (DuckDuckGo, Wikipedia, Hacker News, etc.). No API key required!",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query",
                        },
                        "num_results": {
                            "type": "integer",
                            "description": "Number of results (1-50)",
                            "default": 10,
                        },
                        "engine": {
                            "type": "string",
                            "description": "Search engine (duckduckgo, wikipedia, hackernews, reddit, stackoverflow, academic, google_news)",
                            "enum": ["duckduckgo", "wikipedia", "hackernews", "reddit", "stackoverflow", "academic", "google_news"],
                        },
                        "search_type": {
                            "type": "string",
                            "description": "Type of search",
                            "enum": ["web", "images", "news", "videos", "academic"],
                            "default": "web",
                        },
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "lens_extract",
                "description": "📄 Extract clean, readable content from any URL. Strips ads, navbars, cookie banners, and all junk.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "URL to extract content from",
                        },
                        "include_images": {
                            "type": "boolean",
                            "description": "Extract image URLs",
                            "default": True,
                        },
                    },
                    "required": ["url"],
                },
            },
            {
                "name": "lens_research",
                "description": "🧠 Conduct deep multi-step research. Searches multiple engines, extracts content, and generates a synthesized report.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Research query/question",
                        },
                        "depth": {
                            "type": "string",
                            "description": "Research depth",
                            "enum": ["shallow", "medium", "deep"],
                            "default": "medium",
                        },
                        "include_academic": {
                            "type": "boolean",
                            "description": "Include academic paper search",
                            "default": False,
                        },
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "lens_check_link",
                "description": "🔗 Check if one or more URLs are alive and responsive. Returns status code, response time, and redirect info.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "urls": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "URL(s) to check",
                        },
                    },
                    "required": ["urls"],
                },
            },
            {
                "name": "lens_metadata",
                "description": "🏷️ Extract metadata from a URL: title, description, OG tags, Twitter cards, favicon, content type, and more.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "URL to extract metadata from",
                        },
                    },
                    "required": ["url"],
                },
            },
            {
                "name": "lens_summarize",
                "description": "📝 Summarize text using extractive summarization. No AI model needed — pure algorithmic.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text to summarize",
                        },
                        "length": {
                            "type": "string",
                            "description": "Summary length",
                            "enum": ["brief", "standard", "detailed"],
                            "default": "standard",
                        },
                    },
                    "required": ["text"],
                },
            },
        ]

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle an MCP request"""
        method = request.get("method", "")

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {
                        "name": "lens",
                        "version": "1.0.0",
                    },
                },
            }

        elif method == "notifications/initialized":
            return {"jsonrpc": "2.0", "id": request.get("id"), "result": {}}

        elif method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "result": {"tools": self.tools},
            }

        elif method == "tools/call":
            return self._call_tool(request)

        else:
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }

    def _call_tool(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool call"""
        params = request.get("params", {})
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})

        try:
            if tool_name == "lens_search":
                results = self.lens.search(
                    query=arguments["query"],
                    num_results=arguments.get("num_results", 10),
                    engine=arguments.get("engine"),
                    search_type=arguments.get("search_type", "web"),
                )
                content = json.dumps([r.to_dict() for r in results], indent=2)

            elif tool_name == "lens_extract":
                result = self.lens.extract(
                    url=arguments["url"],
                    include_images=arguments.get("include_images", True),
                )
                content = json.dumps(result.to_dict(), indent=2)

            elif tool_name == "lens_research":
                report = self.lens.research(
                    query=arguments["query"],
                    depth=arguments.get("depth", "medium"),
                    include_academic=arguments.get("include_academic", False),
                )
                content = json.dumps(report.to_dict(), indent=2)

            elif tool_name == "lens_check_link":
                urls = arguments["urls"]
                if isinstance(urls, str):
                    urls = [urls]
                statuses = self.lens.check_links(urls)
                content = json.dumps([s.to_dict() for s in statuses], indent=2)

            elif tool_name == "lens_metadata":
                meta = self.lens.metadata(arguments["url"])
                content = json.dumps(meta.to_dict(), indent=2)

            elif tool_name == "lens_summarize":
                result = self.lens.summarize(
                    text=arguments["text"],
                    length=arguments.get("length", "standard"),
                )
                content = json.dumps(result.to_dict(), indent=2)

            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "error": {"code": -32602, "message": f"Unknown tool: {tool_name}"},
                }

            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "result": {
                    "content": [{"type": "text", "text": content}],
                },
            }

        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "result": {
                    "content": [{"type": "text", "text": f"Error: {str(e)}"}],
                    "isError": True,
                },
            }

    def run_stdio(self):
        """Run the MCP server using stdio transport"""
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue

            try:
                request = json.loads(line)
                response = self.handle_request(request)
                print(json.dumps(response), flush=True)
            except json.JSONDecodeError:
                error_response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "Parse error"},
                }
                print(json.dumps(error_response), flush=True)


def main():
    """Entry point for MCP server"""
    server = MCPServer()
    server.run_stdio()


if __name__ == "__main__":
    main()
