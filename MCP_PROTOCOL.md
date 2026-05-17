# IMAP MCP Protocol Specification

## Overview

The IMAP Message Control Protocol (MCP) is a simple text-based protocol for interacting with IMAP servers through a centralized service.

## Protocol Format

```
COMMAND:JSON_PAYLOAD
```

All commands follow this format where:
- `COMMAND` is a uppercase command name
- `JSON_PAYLOAD` is a JSON-encoded object with command parameters

## Commands

### AUTH - Authenticate User

**Request:**
```
AUTH:{"username": "string", "password": "string"}
```

**Successful Response:**
```json
{
  "status": "SUCCESS",
  "data": {
    "session_id": "session_1",
    "status": "authenticated"
  }
}
```

**Error Response:**
```json
{
  "status": "SUCCESS",
  "data": {
    "error": "Username and password required"
  }
}
```

### LIST - List Messages in Mailbox

**Request:**
```
LIST:{"session_id": "string", "mailbox": "string"}
```

**Parameters:**
- `session_id` (required): Valid session ID from AUTH
- `mailbox` (optional): Mailbox name, defaults to "INBOX"

**Successful Response:**
```json
{
  "status": "SUCCESS",
  "data": {
    "mailbox": "INBOX",
    "message_count": 206,
    "message_ids": ["1", "2", "3", ...]
  }
}
```

### FETCH - Fetch Specific Message

**Request:**
```
FETCH:{"session_id": "string", "message_id": "string", "mailbox": "string"}
```

**Parameters:**
- `session_id` (required): Valid session ID from AUTH
- `message_id` (required): Message ID to fetch
- `mailbox` (optional): Mailbox name, defaults to "INBOX"

**Successful Response:**
```json
{
  "status": "SUCCESS",
  "data": {
    "message_id": "1",
    "raw_message": "Full email content in RFC822 format..."
  }
}
```

### SEND - Send New Message (Simulated)

**Request:**
```
SEND:{"session_id": "string", "message": "string"}
```

**Parameters:**
- `session_id` (required): Valid session ID from AUTH
- `message` (required): Full email message in RFC822 format

**Successful Response:**
```json
{
  "status": "SUCCESS",
  "data": {
    "status": "sent",
    "message": "Message sent successfully (simulated)",
    "message_id": "simulated_id_123"
  }
}
```

## Error Responses

All errors follow this format:

```json
{
  "status": "ERROR",
  "message": "Error description"
}
```

## Session Management

- Sessions are created by the AUTH command
- Session IDs are valid until the server restarts
- Each session maintains authentication state
- Session validation is required for all commands except AUTH

## Connection Details

- **Protocol**: TCP
- **Default Port**: 8080
- **Character Encoding**: UTF-8
- **Message Termination**: Commands are terminated by newline or connection close

## Example Session

```
Client: AUTH:{"username": "user", "password": "pass"}
Server: {"status": "SUCCESS", "data": {"session_id": "session_1", "status": "authenticated"}}

Client: LIST:{"session_id": "session_1", "mailbox": "INBOX"}
Server: {"status": "SUCCESS", "data": {"mailbox": "INBOX", "message_count": 5, "message_ids": ["1", "2", "3", "4", "5"]}}

Client: FETCH:{"session_id": "session_1", "message_id": "1", "mailbox": "INBOX"}
Server: {"status": "SUCCESS", "data": {"message_id": "1", "raw_message": "From: sender@example.com\nTo: user@example.com\n..."}}
```

## Implementation Notes

- The protocol is stateless per connection but maintains session state server-side
- JSON payloads must be valid and properly escaped
- Large message responses may require multiple TCP packets
- Clients should handle connection timeouts and reconnect as needed