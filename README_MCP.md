# IMAP MCP Server (Official MCP Protocol)

A Model Context Protocol (MCP) server for interacting with IMAP email servers. Built using the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).

## Features

- **Official MCP Protocol Support**: Uses the standard Model Context Protocol (v1.x)
- **Tool-Based Interface**: Exposes IMAP operations as MCP tools that can be discovered and called by MCP clients
- **Session Management**: Maintains session state for authenticated users
- **IMAP Operations**: Message listing, fetching, and sending (simulated)
- **Configurable Settings**: Environment variable and config file support

## Requirements

- Python 3.10+ (required by MCP SDK v1.x)
- IMAP server access

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Edit `config.py` or use environment variables:

```bash
export IMAP_HOST=your.imap.server
export IMAP_PORT=993
export IMAP_SSL=True
export IMAP_CERT_FILE=certs/cert.pem
export PROTON_BRIDGE_USERNAME=your_username
export PROTON_BRIDGE_PASSWORD=your_password
export AUTH_REQUIRED=True
```

**Optional environment variables:**
- `MCP_TRANSPORT`: Transport type (`stdio`, `sse`, or `streamable-http`) - default: `stdio`
- `MCP_PORT`: Port for HTTP transports - default: `8000`

## Running the Server

```bash
python mcp_server.py
```

The server runs using stdio transport by default, which is the most common for MCP clients.

### Running with Docker

For containerized deployment, use Docker Compose:

```bash
# 1. Set your IMAP credentials as environment variables
export PROTON_BRIDGE_USERNAME=your_username
export PROTON_BRIDGE_PASSWORD=your_password

# 2. Build and start the container
docker-compose build && docker-compose up

# Or use a .env file:
echo "PROTON_BRIDGE_USERNAME=your_username" > .env
echo "PROTON_BRIDGE_PASSWORD=your_password" >> .env
docker-compose build && docker-compose up
```

This runs the server with **Streamable HTTP transport on port 8000**, allowing HTTP-based MCP clients to connect.

**Connecting to the Dockerized server:**
- MCP Inspector: `npx @modelcontextprotocol/inspector` → Connect to `http://localhost:8000`
- Python client: Use `Client("http://localhost:8000")`

**Docker commands reference:**
```bash
# Build the image
docker-compose build

# Start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```

## Exposed MCP Tools

The server exposes the following MCP tools:

| Tool Name | Description |
|-----------|-------------|
| `imap_auth` | Authenticate with the IMAP server to establish a session |
| `imap_login` | Login to the IMAP server using an existing session |
| `imap_list` | List messages in a specified mailbox |
| `imap_fetch` | Fetch a specific message by its ID from a mailbox |
| `imap_send` | Send a new email message (simulated) |
| `imap_get_sessions` | Get information about all active sessions (debugging) |

## Usage with MCP Clients

### Using the MCP CLI

```bash
# Install the MCP CLI
pip install "mcp[cli]"

# Run the server
python mcp_server.py

# In another terminal, use the MCP CLI to interact
mcp dev mcp_server.py
```

### Using the MCP Inspector

The [MCP Inspector](https://github.com/modelcontextprotocol/inspector) is a great way to explore and test the server:

```bash
# Run the inspector
npx @modelcontextprotocol/inspector
```

### Programmatic Usage (Python)

```python
import asyncio
from mcp import Client

async def main():
    async with Client("http://localhost:8000/mcp") as client:
        # Call the auth tool
        result = await client.call_tool("imap_auth", {
            "username": "your_username",
            "password": "your_password"
        })
        session_id = result[0].text  # Get session_id from response
        
        # List messages
        result = await client.call_tool("imap_list", {
            "session_id": session_id,
            "mailbox": "INBOX"
        })
        print(result)

asyncio.run(main())
```

## HTTP Transport

To run the server with Streamable HTTP transport (for remote clients), the server is already configured to use the transport specified in the `MCP_TRANSPORT` environment variable:

```python
# The server automatically uses the transport from MCP_TRANSPORT env var
# Default is 'stdio', set to 'streamable-http' for HTTP access
```

Then connect with:
```python
import asyncio
from mcp import Client

async def main():
    async with Client("http://localhost:8000") as client:
        tools = await client.list_tools()
        print(tools)

asyncio.run(main())
```

## Example Workflow

1. **Authenticate**: Call `imap_auth` with username and password to get a session_id
2. **List Messages**: Call `imap_list` with session_id to see messages in a mailbox
3. **Fetch Message**: Call `imap_fetch` with session_id and message_id to get message content
4. **Send Message**: Call `imap_send` with session_id and RFC822 message to send email

## Development

The server is structured with:

- `mcp_server.py` - Main MCP server implementation using FastMCP
- `config.py` - Configuration management
- `test_mcp_server.py` - Test script for verifying tool functionality

## Running Tests

```bash
python test_mcp_server.py
```

## Comparison with Original Server

The original `server.py` implements a **custom** "IMAP Message Control Protocol" (not the standard MCP). 

The new `mcp_server.py` implements the **official Model Context Protocol** standard, which means:

- Tools are discoverable via MCP's tool listing mechanism
- Works with any MCP-compatible client
- Uses standardized tool schemas (from type hints)
- Proper error handling via MCP protocol

## License

MIT
