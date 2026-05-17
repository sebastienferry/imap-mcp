# IMAP MCP Server - Model Context Protocol Implementation

This is a proper MCP (Model Context Protocol) server that exposes IMAP email functionality through the official MCP Python SDK.

## Features

- ✅ **MCP Compliant**: Uses official MCP Python SDK v1.27.1
- ✅ **Structured Tools**: Properly typed IMAP operations
- ✅ **Resources**: Email content as MCP resources
- ✅ **Streamable HTTP Transport**: Modern MCP transport
- ✅ **Proton Bridge Support**: Works with ProtonMail's IMAP bridge

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or with pipx for isolated environment
pipx install mcp
```

## Configuration

Create a `.env` file with your IMAP settings:

```env
# IMAP Server Configuration (Proton Bridge defaults)
IMAP_HOST=127.0.0.1
IMAP_PORT=1143
IMAP_SSL=false
IMAP_CERT_FILE=certs/cert.pem

# MCP Server Configuration
MCP_HOST=localhost
MCP_PORT=8080

# Authentication (required for Proton Bridge)
AUTH_REQUIRED=true
PROTON_BRIDGE_USERNAME=your_username
PROTON_BRIDGE_PASSWORD=your_password
```

## Running the Server

```bash
# Start the MCP IMAP server
python3 mcp_imap_server.py

# The server will be available at: http://localhost:8080/mcp
```

## MCP Tools Available

### Connection Management
- `connect_imap()` - Connect to IMAP server
- `disconnect_imap()` - Disconnect from IMAP server

### Mailbox Operations
- `list_mailboxes()` - List all available mailboxes with message counts
- Returns: `list[MailboxInfo]` with name, message_count, unread_count

### Message Operations
- `list_messages(mailbox: str = "INBOX", limit: int = 20)` - List messages in a mailbox
- Returns: `list[EmailSummary]` with message_id, subject, from_email, date, snippet

- `get_email(message_id: str, mailbox: str = "INBOX")` - Get email headers
- Returns: `EmailHeader` with from_email, to_email, subject, date, message_id

- `search_emails(query: str, mailbox: str = "INBOX")` - Search emails using IMAP query
- Returns: `list[EmailSummary]`

### Resources
- `imap://email/{message_id}` - Get full email content as resource
- Returns: Raw email content (RFC822 format)

## Testing with MCP Client

```bash
# Run the test client
python3 mcp_imap_client.py

# This will:
# 1. Connect to the MCP server
# 2. List available tools and resources
# 3. Test IMAP connection
# 4. List mailboxes and messages
# 5. Fetch email details
# 6. Access email content via resources
```

## MCP Protocol Compliance

This server implements the Model Context Protocol specification:

- **Transport**: Streamable HTTP (recommended for production)
- **Tools**: Properly typed with Pydantic models for structured output
- **Resources**: URI-based resource access
- **Error Handling**: MCP-compliant error responses
- **State Management**: Stateless HTTP mode for scalability

## Data Models

### EmailHeader
```python
class EmailHeader(BaseModel):
    from_email: str  # Sender email address
    to_email: str    # Recipient email address
    subject: str     # Email subject
    date: str        # Email date
    message_id: str  # Email message ID
```

### EmailSummary
```python
class EmailSummary(BaseModel):
    message_id: str  # Message ID
    subject: str     # Email subject
    from_email: str  # Sender email
    date: str        # Email date
    snippet: str     # Short preview of email content
```

### MailboxInfo
```python
class MailboxInfo(BaseModel):
    name: str        # Mailbox name
    message_count: int  # Number of messages
    unread_count: int   # Number of unread messages
```

## IMAP Query Examples

The `search_emails` tool supports standard IMAP search queries:

- `UNSEEN` - Unread emails
- `FROM "sender@example.com"` - Emails from specific sender
- `SUBJECT "meeting"` - Emails with subject containing "meeting"
- `SINCE "01-Jan-2024"` - Emails since specific date
- `BEFORE "01-Jan-2024"` - Emails before specific date

## Docker Support

The server can be containerized using the included Dockerfile:

```bash
docker build -t imap-mcp-server .
docker run -p 8080:8080 --env-file .env imap-mcp-server
```

## Integration with Claude

This MCP server can be integrated with Claude AI:

```bash
# Install the server in Claude
claude mcp add --transport http imap-server http://localhost:8080/mcp

# Claude can now use the IMAP tools:
# - "List my unread emails"
# - "Show me emails from John"
# - "Search for meeting invitations"
```

## Security

- **Authentication**: Uses Proton Bridge credentials (configured via .env)
- **TLS**: Optional SSL/TLS support for IMAP connections
- **MCP Transport**: Secure HTTP transport

## Error Handling

The server handles errors gracefully:
- Connection failures return structured error responses
- Invalid message IDs return proper error models
- IMAP protocol errors are caught and logged

## Performance

- **Connection Pooling**: Single IMAP connection reused for multiple operations
- **Efficient Fetching**: Only fetches necessary data (headers vs full messages)
- **Stateless Design**: Can scale horizontally with proper session management

## Future Enhancements

- [ ] OAuth authentication support
- [ ] Email sending functionality
- [ ] Attachment handling
- [ ] Folder management (create, delete, rename)
- [ ] Message flags and labels
- [ ] Pagination for large mailboxes

## License

MIT License - See LICENSE file for details.