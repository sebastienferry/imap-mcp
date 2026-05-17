# IMAP MCP Server

A simple IMAP Message Control Protocol (MCP) server implementation in Python.

## Features

- IMAP client integration
- MCP protocol support
- Basic authentication
- Message listing, fetching, and sending
- Configurable settings

## Requirements

- Python 3.7+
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
export MCP_PORT=8080
export DEFAULT_USERNAME=your_username
export DEFAULT_PASSWORD=your_password
```

## Running the Server

```bash
python server.py
```

## MCP Protocol

The server supports the following MCP commands:

- `AUTH` - Authenticate user
- `LOGIN` - Login to IMAP server
- `LIST` - List messages in mailbox
- `FETCH` - Fetch specific message
- `SEND` - Send new message

## Example Usage

Connect to the MCP server on port 8080 and send commands in the format:

```
AUTH:{"username":"user","password":"password"}
LOGIN:{"session_id":"session_1"}
LIST:{"session_id":"session_1","mailbox":"INBOX"}
```

## Development

The server is structured with:

- `server.py` - Main server implementation
- `config.py` - Configuration management
- `handlers/` - Command handlers
  - `auth.py` - Authentication handlers
  - `message.py` - Message operation handlers

## License

MIT