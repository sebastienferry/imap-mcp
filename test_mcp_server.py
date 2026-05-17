#!/usr/bin/env python3
"""
Simple test to verify MCP server can start
"""

from mcp.server.fastmcp import FastMCP

# Create a minimal MCP server
mcp = FastMCP("Test Server", json_response=True, stateless_http=True)

@mcp.tool()
def test_tool() -> str:
    """A simple test tool"""
    return "Hello from MCP!"

if __name__ == "__main__":
    print("Starting minimal MCP test server...")
    try:
        # Configure settings
        mcp.settings.host = "0.0.0.0"
        mcp.settings.port = 8080
        mcp.run(transport="streamable-http")
    except Exception as e:
        print(f"Error starting server: {e}")
        import traceback
        traceback.print_exc()