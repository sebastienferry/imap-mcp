#!/usr/bin/env python3
"""
IMAP MCP Server using the official Model Context Protocol Python SDK

This server exposes IMAP functionality as MCP tools that can be discovered
and called by MCP clients.
"""

import logging
import threading
import ssl
from typing import Dict, Optional, Any, List
from imaplib2 import IMAP4
from dotenv import load_dotenv

from mcp.server import FastMCP

# Load environment variables
load_dotenv()

# Import config
from config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('IMAPMCPServer')


class IMAPClientManager:
    """Manages IMAP connections with session state."""
    
    def __init__(self):
        self.config = Config()
        self.imap_client: Optional[IMAP4] = None
        self.connected = False
        self.lock = threading.Lock()
        self.sessions: Dict[str, Dict] = {}  # session_id -> session_data
    
    def connect_imap(self) -> bool:
        """Connect to IMAP server."""
        with self.lock:
            try:
                # Create a completely new IMAP connection
                if self.config.IMAP_SSL:
                    try:
                        ssl_context = ssl.create_default_context(
                            cafile=self.config.IMAP_CERT_FILE
                        )
                        new_client = IMAP4(
                            host=self.config.IMAP_HOST,
                            port=self.config.IMAP_PORT,
                            ssl_context=ssl_context
                        )
                    except Exception:
                        # Fall back to non-SSL
                        new_client = IMAP4(
                            host=self.config.IMAP_HOST,
                            port=self.config.IMAP_PORT
                        )
                else:
                    new_client = IMAP4(
                        host=self.config.IMAP_HOST,
                        port=self.config.IMAP_PORT
                    )
                
                # Login if required
                if self.config.AUTH_REQUIRED:
                    logger.info("Attempting IMAP login")
                    new_client.login(
                        self.config.PROTON_BRIDGE_USERNAME,
                        self.config.PROTON_BRIDGE_PASSWORD
                    )
                    logger.info("IMAP login successful")
                
                # Clean up old connection
                if self.imap_client:
                    try:
                        self.imap_client.logout()
                        self.imap_client.close()
                    except Exception:
                        pass
                
                # Use the new connection
                self.imap_client = new_client
                self.connected = True
                return True
                
            except Exception as e:
                logger.error(f"Failed to connect to IMAP server: {e}")
                self.connected = False
                return False
    
    def validate_session(self, session_id: str) -> bool:
        """Validate if session is active and authenticated."""
        session = self.sessions.get(session_id)
        return session is not None and session.get('authenticated', False)


# Global client manager instance
client_manager = IMAPClientManager()


def create_mcp_server(port: int = 8000) -> FastMCP:
    """Create and configure the MCP server with IMAP tools."""
    
    mcp = FastMCP(
        name="imap-mcp-server",
        instructions="A MCP server for interacting with IMAP email servers. "
                     "Use the auth tool first to establish a session, then use other tools with your session_id.",
        website_url="https://github.com/modelcontextprotocol/python-sdk",
        host="0.0.0.0",
        port=port,
        streamable_http_path="/"
    )
    
    # ============================================================
    # TOOL: AUTH - Authenticate user
    # ============================================================
    @mcp.tool(
        name="imap_auth",
        title="IMAP Authentication",
        description="Authenticate with the IMAP server to establish a session. "
                   "This session ID will be used for subsequent IMAP operations."
    )
    def imap_auth(username: str, password: str) -> Dict[str, Any]:
        """Authenticate user and create a session.
        
        Args:
            username: IMAP username
            password: IMAP password
            
        Returns:
            Session information with session_id and status
        """
        if not username or not password:
            return {"error": "Username and password required", "status": "ERROR"}
        
        # Simple authentication check
        if (username == client_manager.config.PROTON_BRIDGE_USERNAME and 
            password == client_manager.config.PROTON_BRIDGE_PASSWORD):
            
            # Create session
            session_id = f"session_{len(client_manager.sessions) + 1}"
            client_manager.sessions[session_id] = {
                'username': username,
                'authenticated': True
            }
            
            logger.info(f"User {username} authenticated successfully")
            return {
                "session_id": session_id,
                "status": "authenticated",
                "message": "Authentication successful"
            }
        
        return {"error": "Invalid credentials", "status": "ERROR"}
    
    # ============================================================
    # TOOL: LOGIN - Login to IMAP server (connects the IMAP client)
    # ============================================================
    @mcp.tool(
        name="imap_login",
        title="IMAP Login",
        description="Login to the IMAP server using an existing session. "
                   "Must be called after auth to establish the IMAP connection."
    )
    def imap_login(session_id: str) -> Dict[str, Any]:
        """Login to IMAP server with an existing session.
        
        Args:
            session_id: Valid session ID from auth
            
        Returns:
            Login status
        """
        if not session_id or session_id not in client_manager.sessions:
            return {"error": "Invalid session", "status": "ERROR"}
        
        session = client_manager.sessions[session_id]
        if not session.get('authenticated'):
            return {"error": "Not authenticated", "status": "ERROR"}
        
        try:
            # Reconnect to IMAP with session credentials
            if client_manager.connect_imap():
                return {"status": "logged_in", "message": "Successfully logged in to IMAP server"}
            else:
                return {"error": "Failed to connect to IMAP server", "status": "ERROR"}
        
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return {"error": f"Login failed: {str(e)}", "status": "ERROR"}
    
    # ============================================================
    # TOOL: LIST - List messages in mailbox
    # ============================================================
    @mcp.tool(
        name="imap_list",
        title="List Messages",
        description="List messages in a specified mailbox. "
                   "Returns message count and message IDs."
    )
    def imap_list(session_id: str, mailbox: str = "INBOX") -> Dict[str, Any]:
        """List messages in a mailbox.
        
        Args:
            session_id: Valid session ID from auth
            mailbox: Mailbox name (defaults to INBOX)
            
        Returns:
            Mailbox information with message count and IDs
        """
        if not client_manager.validate_session(session_id):
            return {"error": "Invalid or unauthenticated session", "status": "ERROR"}
        
        try:
            # Ensure IMAP connection
            if not client_manager.connect_imap():
                return {"error": "Failed to connect to IMAP server", "status": "ERROR"}
            
            # Try to select the mailbox first
            try:
                result, _ = client_manager.imap_client.select(mailbox)
                if result != 'OK':
                    return {"error": f"Failed to select mailbox: {mailbox}", "status": "ERROR"}
            except Exception as e:
                # If we get an error about already being selected, that's fine
                if 'command SELECT illegal in state' not in str(e):
                    logger.error(f"IMAP select error: {str(e)}")
                    return {"error": f"IMAP operation failed: {str(e)}", "status": "ERROR"}
            
            # Search for messages
            result, messages = client_manager.imap_client.search(None, 'ALL')
            if result != 'OK':
                return {"error": "Failed to search messages", "status": "ERROR"}
            
            # Ensure message_ids is a string (not bytes)
            if isinstance(messages[0], bytes):
                message_ids = messages[0].decode().split()
            else:
                message_ids = messages[0].split()
            
            return {
                "mailbox": mailbox,
                "message_count": len(message_ids),
                "message_ids": message_ids,
                "status": "SUCCESS"
            }
        
        except Exception as e:
            logger.error(f"Failed to list messages: {e}")
            return {"error": f"Failed to list messages: {str(e)}", "status": "ERROR"}
    
    # ============================================================
    # TOOL: FETCH - Fetch specific message
    # ============================================================
    @mcp.tool(
        name="imap_fetch",
        title="Fetch Message",
        description="Fetch a specific message by its ID from a mailbox. "
                   "Returns the full email content in RFC822 format."
    )
    def imap_fetch(session_id: str, message_id: str, mailbox: str = "INBOX") -> Dict[str, Any]:
        """Fetch a specific message.
        
        Args:
            session_id: Valid session ID from auth
            message_id: Message ID to fetch
            mailbox: Mailbox name (defaults to INBOX)
            
        Returns:
            Message data with message_id and raw_message content
        """
        if not client_manager.validate_session(session_id):
            return {"error": "Invalid or unauthenticated session", "status": "ERROR"}
        
        if not message_id:
            return {"error": "Message ID required", "status": "ERROR"}
        
        try:
            # Ensure IMAP connection
            if not client_manager.connect_imap():
                return {"error": "Failed to connect to IMAP server", "status": "ERROR"}
            
            # Try to select the mailbox first
            try:
                result, _ = client_manager.imap_client.select(mailbox)
                if result != 'OK':
                    return {"error": f"Failed to select mailbox: {mailbox}", "status": "ERROR"}
            except Exception as e:
                if 'command SELECT illegal in state' not in str(e):
                    logger.error(f"IMAP select error in FETCH: {str(e)}")
                    return {"error": f"IMAP operation failed: {str(e)}", "status": "ERROR"}
            
            # Fetch message
            result, message_data = client_manager.imap_client.fetch(message_id, '(RFC822)')
            if result != 'OK':
                return {"error": "Failed to fetch message", "status": "ERROR"}
            
            # Parse message data
            raw_message = message_data[0][1]
            # Decode and escape for JSON compatibility
            raw_message_str = raw_message.decode()
            
            return {
                "message_id": message_id,
                "mailbox": mailbox,
                "raw_message": raw_message_str,
                "status": "SUCCESS"
            }
        
        except Exception as e:
            logger.error(f"Failed to fetch message: {e}")
            return {"error": f"Failed to fetch message: {str(e)}", "status": "ERROR"}
    
    # ============================================================
    # TOOL: SEND - Send new message
    # ============================================================
    @mcp.tool(
        name="imap_send",
        title="Send Message",
        description="Send a new email message. "
                   "Message should be in RFC822 format (full email with headers and body)."
    )
    def imap_send(session_id: str, message: str) -> Dict[str, Any]:
        """Send a new message.
        
        Args:
            session_id: Valid session ID from auth
            message: Full email message in RFC822 format
            
        Returns:
            Status of the send operation
        """
        if not client_manager.validate_session(session_id):
            return {"error": "Invalid or unauthenticated session", "status": "ERROR"}
        
        if not message:
            return {"error": "Message data required", "status": "ERROR"}
        
        try:
            # Ensure IMAP connection
            if not client_manager.connect_imap():
                return {"error": "Failed to connect to IMAP server", "status": "ERROR"}
            
            # Send the message (this is a placeholder - actual implementation would send via SMTP)
            # For now, we'll just log and return success
            logger.info(f"Message sent (simulated): {len(message)} bytes")
            
            return {
                "status": "sent",
                "message": "Message sent successfully (simulated)",
                "message_id": "simulated_id_123",
                "size_bytes": len(message)
            }
        
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return {"error": f"Failed to send message: {str(e)}", "status": "ERROR"}
    
    # ============================================================
    # TOOL: GET_SESSIONS - List active sessions (for debugging)
    # ============================================================
    @mcp.tool(
        name="imap_get_sessions",
        title="Get Active Sessions",
        description="Get information about all active sessions. Useful for debugging."
    )
    def imap_get_sessions() -> Dict[str, Any]:
        """Get information about all active sessions."""
        sessions = []
        for session_id, session_data in client_manager.sessions.items():
            sessions.append({
                "session_id": session_id,
                "username": session_data.get('username', 'unknown'),
                "authenticated": session_data.get('authenticated', False)
            })
        
        return {
            "sessions": sessions,
            "count": len(sessions)
        }
    
    return mcp


def main():
    """Run the MCP server."""
    import asyncio
    import os
    
    # Determine transport and port from environment first
    transport = os.getenv('MCP_TRANSPORT', 'stdio')
    port = int(os.getenv('MCP_PORT', '8000'))
    
    # Create the MCP server with the correct port
    mcp = create_mcp_server(port=port)
    
    # List available tools for logging
    async def log_tools():
        tools = await mcp.list_tools()
        logger.info(f"Starting IMAP MCP server with {len(tools)} tools:")
        for tool in tools:
            logger.info(f"  - {tool.name}: {tool.description}")
    
    asyncio.run(log_tools())
    
    logger.info(f"Using transport: {transport}, port: {port}")
    logger.info(f"FastMCP configured with: host={mcp.host if hasattr(mcp, 'host') else 'N/A'}, port={mcp.port if hasattr(mcp, 'port') else 'N/A'}")
    
    # Run the server
    # stdio: for direct pipe communication (default for CLI)
    # sse: for Server-Sent Events (HTTP based, good for Docker)
    # streamable-http: for Streamable HTTP (another HTTP option)
    logger.info(f"Starting MCP server with {transport} transport...")
    
    if transport == 'sse':
        import asyncio
        asyncio.run(mcp.run_sse_async())
    elif transport == 'streamable-http':
        import asyncio
        asyncio.run(mcp.run_streamable_http_async())
    elif transport == 'stdio':
        mcp.run(transport=transport)
    else:
        mcp.run(transport=transport)


if __name__ == '__main__':
    main()
