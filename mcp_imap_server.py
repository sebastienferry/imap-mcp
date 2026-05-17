#!/opt/homebrew/opt/python@3.14/bin/python3.14
"""
MCP IMAP Server - Proper Model Context Protocol implementation
Uses the official MCP Python SDK to expose IMAP functionality
"""

import os
from typing import Annotated
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.session import ServerSession
from imaplib2 import IMAP4
import ssl
from config import Config

# Load configuration
config = Config()

# Create MCP server
mcp = FastMCP(
    name="IMAP MCP Server",
    instructions="Provides IMAP email access through Model Context Protocol",
    json_response=True,
    stateless_http=True
)


# Models for structured output
class EmailHeader(BaseModel):
    """Email header information"""
    from_email: str = Field(description="Sender email address")
    to_email: str = Field(description="Recipient email address")
    subject: str = Field(description="Email subject")
    date: str = Field(description="Email date")
    message_id: str = Field(description="Email message ID")


class EmailSummary(BaseModel):
    """Summary of an email message"""
    message_id: str = Field(description="Message ID")
    subject: str = Field(description="Email subject")
    from_email: str = Field(description="Sender email")
    date: str = Field(description="Email date")
    snippet: str = Field(description="Short preview of email content")


class MailboxInfo(BaseModel):
    """Information about a mailbox"""
    name: str = Field(description="Mailbox name")
    message_count: int = Field(description="Number of messages")
    unread_count: int = Field(description="Number of unread messages")


class IMAPConnection:
    """IMAP connection manager"""
    def __init__(self):
        self.client = None
        self.connected = False
    
    def connect(self):
        """Connect to IMAP server"""
        try:
            if config.IMAP_SSL:
                ssl_context = ssl.create_default_context(
                    cafile=config.IMAP_CERT_FILE
                )
                self.client = IMAP4(
                    host=config.IMAP_HOST,
                    port=config.IMAP_PORT,
                    ssl_context=ssl_context
                )
            else:
                self.client = IMAP4(
                    host=config.IMAP_HOST,
                    port=config.IMAP_PORT
                )
            
            if config.AUTH_REQUIRED:
                self.client.login(
                    config.PROTON_BRIDGE_USERNAME,
                    config.PROTON_BRIDGE_PASSWORD
                )
            
            self.connected = True
            return True
        except Exception as e:
            print(f"IMAP connection failed: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Disconnect from IMAP server"""
        if self.client:
            try:
                self.client.logout()
            except:
                pass
            self.client = None
            self.connected = False


# Create connection manager
imap_conn = IMAPConnection()


@mcp.tool()
def connect_imap() -> str:
    """Connect to the IMAP server"""
    if imap_conn.connect():
        return "✓ Successfully connected to IMAP server"
    else:
        return "✗ Failed to connect to IMAP server"


@mcp.tool()
def disconnect_imap() -> str:
    """Disconnect from the IMAP server"""
    imap_conn.disconnect()
    return "✓ Disconnected from IMAP server"


@mcp.tool()
def list_mailboxes() -> list[MailboxInfo]:
    """List all available mailboxes"""
    if not imap_conn.connected:
        if not imap_conn.connect():
            return []
    
    try:
        result, mailboxes = imap_conn.client.list()
        if result != 'OK':
            return []
        
        mailbox_list = []
        for mailbox in mailboxes:
            if isinstance(mailbox, bytes):
                mailbox = mailbox.decode()
            
            # Parse mailbox info (simplified)
            parts = mailbox.split(' " " ')
            if len(parts) >= 2:
                name = parts[1].strip('"')
                
                # Get message counts
                status_result, status_data = imap_conn.client.status(name, '(MESSAGES UNSEEN)')
                if status_result == 'OK':
                    status = status_data[0].decode()
                    messages = 0
                    unread = 0
                    
                    # Parse status response
                    for item in status.split():
                        if item.startswith('MESSAGES'):
                            messages = int(item.split('(')[1].rstrip(')'))
                        elif item.startswith('UNSEEN'):
                            unread = int(item.split('(')[1].rstrip(')'))
                    
                    mailbox_list.append(MailboxInfo(
                        name=name,
                        message_count=messages,
                        unread_count=unread
                    ))
        
        return mailbox_list
    except Exception as e:
        print(f"Error listing mailboxes: {e}")
        return []


@mcp.tool()
def list_messages(
    mailbox: str = "INBOX",
    limit: int = 20
) -> list[EmailSummary]:
    """List messages in a mailbox"""
    if not imap_conn.connected:
        if not imap_conn.connect():
            return []
    
    try:
        # Select mailbox
        result, _ = imap_conn.client.select(mailbox)
        if result != 'OK':
            return []
        
        # Search for messages
        search_result, messages = imap_conn.client.search(None, 'ALL')
        if search_result != 'OK':
            return []
        
        # Get message IDs
        if isinstance(messages[0], bytes):
            message_ids = messages[0].decode().split()
        else:
            message_ids = messages[0].split()
        
        # Limit results
        message_ids = message_ids[:limit]
        
        summaries = []
        for msg_id in message_ids:
            # Fetch header only for summary
            fetch_result, msg_data = imap_conn.client.fetch(msg_id, '(BODY.PEEK[HEADER])')
            if fetch_result != 'OK':
                continue
            
            raw_message = msg_data[0][1].decode()
            
            # Parse headers (simplified)
            subject = "No subject"
            from_email = "unknown@unknown.com"
            date = "Unknown date"
            snippet = ""
            
            for line in raw_message.split('\n'):
                if line.startswith('Subject:'):
                    subject = line[9:].strip()
                elif line.startswith('From:'):
                    from_email = line[6:].strip()
                elif line.startswith('Date:'):
                    date = line[6:].strip()
                
                # Get first few lines for snippet
                if line.strip() == '' and not snippet:
                    # Next lines would be body preview
                    pass
            
            # Get a snippet from body
            body_result, body_data = imap_conn.client.fetch(msg_id, '(BODY.PEEK[TEXT]<>1-200)')
            if body_result == 'OK':
                body_text = body_data[0][1].decode()
                # Clean up snippet
                snippet = body_text.replace('\r', '').replace('\n', ' ').strip()[:100] + "..."
            
            summaries.append(EmailSummary(
                message_id=msg_id.decode() if isinstance(msg_id, bytes) else msg_id,
                subject=subject,
                from_email=from_email,
                date=date,
                snippet=snippet
            ))
        
        return summaries
    except Exception as e:
        print(f"Error listing messages: {e}")
        return []


@mcp.tool()
def get_email(
    message_id: str,
    mailbox: str = "INBOX"
) -> EmailHeader:
    """Get full email headers and content"""
    if not imap_conn.connected:
        if not imap_conn.connect():
            return EmailHeader(
                from_email="error@server.com",
                to_email="error@server.com", 
                subject="Connection Error",
                date="Error",
                message_id="error"
            )
    
    try:
        # Select mailbox
        result, _ = imap_conn.client.select(mailbox)
        if result != 'OK':
            return EmailHeader(
                from_email="error@server.com",
                to_email="error@server.com", 
                subject="Mailbox Error",
                date="Error",
                message_id="error"
            )
        
        # Fetch full message
        fetch_result, msg_data = imap_conn.client.fetch(message_id, '(RFC822)')
        if fetch_result != 'OK':
            return EmailHeader(
                from_email="error@server.com",
                to_email="error@server.com", 
                subject="Fetch Error",
                date="Error",
                message_id="error"
            )
        
        raw_message = msg_data[0][1].decode()
        
        # Parse headers
        headers = {}
        current_header = None
        
        for line in raw_message.split('\n'):
            if line.strip() == '':
                break  # End of headers
            
            if line.startswith(' ') or line.startswith('\t'):
                # Continuation of previous header
                if current_header:
                    headers[current_header] += ' ' + line.strip()
            else:
                # New header
                if ':' in line:
                    key, value = line.split(':', 1)
                    current_header = key.strip()
                    headers[current_header] = value.strip()
        
        return EmailHeader(
            from_email=headers.get('From', 'unknown@unknown.com'),
            to_email=headers.get('To', 'unknown@unknown.com'),
            subject=headers.get('Subject', 'No subject'),
            date=headers.get('Date', 'Unknown date'),
            message_id=headers.get('Message-ID', 'unknown')
        )
    except Exception as e:
        print(f"Error getting email: {e}")
        return EmailHeader(
            from_email="error@server.com",
            to_email="error@server.com", 
            subject="Error",
            date="Error",
            message_id="error"
        )


@mcp.tool()
def search_emails(
    query: str,
    mailbox: str = "INBOX"
) -> list[EmailSummary]:
    """Search emails using IMAP search query"""
    if not imap_conn.connected:
        if not imap_conn.connect():
            return []
    
    try:
        # Select mailbox
        result, _ = imap_conn.client.select(mailbox)
        if result != 'OK':
            return []
        
        # Perform search
        search_result, messages = imap_conn.client.search(None, query)
        if search_result != 'OK':
            return []
        
        # Process results (similar to list_messages)
        if isinstance(messages[0], bytes):
            message_ids = messages[0].decode().split()
        else:
            message_ids = messages[0].split()
        
        summaries = []
        for msg_id in message_ids[:10]:  # Limit to 10 results
            fetch_result, msg_data = imap_conn.client.fetch(msg_id, '(BODY.PEEK[HEADER])')
            if fetch_result != 'OK':
                continue
            
            raw_message = msg_data[0][1].decode()
            
            # Parse headers (simplified)
            subject = "No subject"
            from_email = "unknown@unknown.com"
            date = "Unknown date"
            
            for line in raw_message.split('\n'):
                if line.startswith('Subject:'):
                    subject = line[9:].strip()
                elif line.startswith('From:'):
                    from_email = line[6:].strip()
                elif line.startswith('Date:'):
                    date = line[6:].strip()
            
            summaries.append(EmailSummary(
                message_id=msg_id.decode() if isinstance(msg_id, bytes) else msg_id,
                subject=subject,
                from_email=from_email,
                date=date,
                snippet=""
            ))
        
        return summaries
    except Exception as e:
        print(f"Error searching emails: {e}")
        return []


# Resource for getting email content
@mcp.resource("imap://email/{message_id}")
def get_email_resource(message_id: str) -> str:
    """Get full email content as a resource"""
    if not imap_conn.connected:
        if not imap_conn.connect():
            return "Connection failed"
    
    try:
        # Select INBOX by default for resource access
        result, _ = imap_conn.client.select("INBOX")
        if result != 'OK':
            return "Mailbox selection failed"
        
        # Fetch full message
        fetch_result, msg_data = imap_conn.client.fetch(message_id, '(RFC822)')
        if fetch_result != 'OK':
            return "Message fetch failed"
        
        return msg_data[0][1].decode()
    except Exception as e:
        return f"Error: {str(e)}"


if __name__ == "__main__":
    print("Starting MCP IMAP Server...")
    print(f"IMAP Host: {config.IMAP_HOST}:{config.IMAP_PORT}")
    print(f"MCP Server: http://{config.MCP_HOST}:{config.MCP_PORT}")
    
    # Configure server settings
    mcp.settings.host = config.MCP_HOST
    mcp.settings.port = config.MCP_PORT
    
    mcp.run(transport="streamable-http")