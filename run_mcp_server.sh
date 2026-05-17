#!/bin/bash
# Wrapper script to run MCP IMAP server with correct Python path

echo "Starting MCP IMAP Server..."
echo "Using Python: $(/opt/homebrew/opt/python@3.14/bin/python3.14 --version)"

# Change to script directory
cd "$(dirname "$0")"

# Run the server with correct Python
exec /opt/homebrew/opt/python@3.14/bin/python3.14 mcp_imap_server.py