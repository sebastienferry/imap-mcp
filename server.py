#!/usr/bin/env python3
"""
Simple IMAP MCP Server - Simplified Version
Handles IMAP connections and provides MCP protocol support
"""

import logging
import threading
import json
import socket
from typing import Dict, Optional, Any
from imaplib2 import IMAP4
from config import Config
from dotenv import load_dotenv

class IMAPMCPServer:
    def __init__(self):
        # Load environment variables from .env file
        load_dotenv()
        self.config = Config()
        self.imap_client: Optional[IMAP4] = None
        self.connected = False
        self.mcp_handlers: Dict[str, callable] = {}
        self.lock = threading.Lock()
        
        self._setup_logging()
        self._register_handlers()
    
    def _setup_logging(self):
        """Configure logging based on config"""
        logging.basicConfig(
            level=self.config.LOG_LEVEL,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.config.LOG_FILE),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('IMAPMCPServer')
    
    def _register_handlers(self):
        """Register MCP command handlers"""
        from handlers.auth import AuthHandler
        from handlers.message import MessageHandler
        
        # Create single auth handler instance for shared session management
        self.auth_handler = AuthHandler(self)
        message_handler = MessageHandler(self)
        
        # Register auth handlers
        self.mcp_handlers['AUTH'] = self.auth_handler.handle_auth
        self.mcp_handlers['LOGIN'] = self.auth_handler.handle_login
        
        # Register message handlers
        self.mcp_handlers['LIST'] = message_handler.handle_list
        self.mcp_handlers['FETCH'] = message_handler.handle_fetch
        self.mcp_handlers['SEND'] = message_handler.handle_send

    def connect_imap(self):
        """Connect to IMAP server - simplified version"""
        with self.lock:
            try:
                # Create a completely new IMAP connection
                if self.config.IMAP_SSL:
                    import ssl
                    try:
                        ssl_context = ssl.create_default_context(
                            cafile=self.config.IMAP_CERT_FILE
                        )
                        new_client = IMAP4(
                            host=self.config.IMAP_HOST,
                            port=self.config.IMAP_PORT,
                            ssl_context=ssl_context
                        )
                    except:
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
                    self.logger.info("Attempting IMAP login")
                    new_client.login(
                        self.config.PROTON_BRIDGE_USERNAME,
                        self.config.PROTON_BRIDGE_PASSWORD
                    )
                    self.logger.info("IMAP login successful")
                
                # Clean up old connection
                if self.imap_client:
                    try:
                        self.imap_client.logout()
                        self.imap_client.close()
                    except:
                        pass
                
                # Use the new connection
                self.imap_client = new_client
                self.connected = True
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to connect to IMAP server: {e}")
                self.connected = False
                return False

    def handle_mcp_command(self, command: str, data: dict) -> dict:
        """Handle incoming MCP commands"""
        cmd = command.upper()
        if cmd not in self.mcp_handlers:
            return {'status': 'ERROR', 'message': f'Unknown command: {cmd}'}
        
        try:
            # Ensure IMAP connection for commands that need it
            if cmd in ['LIST', 'FETCH', 'SEND'] and not self.connect_imap():
                return {'status': 'ERROR', 'message': 'Failed to connect to IMAP server'}
            
            handler = self.mcp_handlers[cmd]
            result = handler(data)
            return {'status': 'SUCCESS', 'data': result}
        
        except Exception as e:
            self.logger.error(f"Error handling command {cmd}: {e}")
            return {'status': 'ERROR', 'message': str(e)}

    def start_mcp_server(self):
        """Start the MCP server"""
        import socket
        import json
        
        self.logger.info(f"Starting MCP server on {self.config.MCP_HOST}:{self.config.MCP_PORT}")
        
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((self.config.MCP_HOST, self.config.MCP_PORT))
            s.listen()
            self.logger.info(f"MCP server listening on {self.config.MCP_HOST}:{self.config.MCP_PORT}")
            
            try:
                while True:
                    conn, addr = s.accept()
                    with conn:
                        self.logger.info(f"New connection from {addr}")
                        self._handle_client_connection(conn, addr)
            except KeyboardInterrupt:
                self.logger.info("Server shutting down")
            except Exception as e:
                self.logger.error(f"Server error: {e}")

    def _handle_client_connection(self, conn, addr):
        """Handle individual client connections"""
        try:
            with conn:
                while True:
                    data = conn.recv(1024)
                    if not data:
                        break
                    
                    try:
                        # Parse MCP command
                        command_str = data.decode().strip()
                        if ':' in command_str:
                            command, payload = command_str.split(':', 1)
                            
                            # Parse JSON payload
                            try:
                                payload_data = json.loads(payload)
                            except json.JSONDecodeError:
                                payload_data = {}
                            
                            # Handle command
                            result = self.handle_mcp_command(command, payload_data)
                            
                            # Send response
                            response = json.dumps(result).encode()
                            conn.sendall(response)
                        
                    except Exception as e:
                        self.logger.error(f"Error processing command from {addr}: {e}")
                        error_response = json.dumps({'status': 'ERROR', 'message': str(e)}).encode()
                        conn.sendall(error_response)
                        
        except Exception as e:
            self.logger.error(f"Error handling client {addr}: {e}")
        finally:
            self.logger.info(f"Connection closed: {addr}")

def main():
    server = IMAPMCPServer()
    server.start_mcp_server()

if __name__ == '__main__':
    main()