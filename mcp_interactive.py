#!/usr/bin/env python3
"""
Interactive MCP Client - REPL interface for IMAP MCP Server
"""

import socket
import json
import readline
from config import Config

class InteractiveMCPClient:
    def __init__(self, host='localhost', port=8080):
        self.host = host
        self.port = port
        self.socket = None
        self.session_id = None
        self.config = Config()
    
    def connect(self):
        """Connect to MCP server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            print(f"✓ Connected to MCP server at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False
    
    def send_command(self, command, data={}):
        """Send MCP command and return response"""
        if not self.socket:
            if not self.connect():
                return None
        
        try:
            # Format command
            command_str = f"{command}:{json.dumps(data)}"
            self.socket.sendall(command_str.encode())
            
            # Receive response in chunks for large messages
            response_chunks = []
            while True:
                chunk = self.socket.recv(4096).decode()
                if not chunk:
                    break
                response_chunks.append(chunk)
                # Stop if we have complete JSON (ends with })
                if chunk.endswith('}'):
                    break
            
            response = ''.join(response_chunks)
            
            # Try to parse JSON, but handle large responses gracefully
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                # For FETCH commands with large emails, return raw response
                if command == 'FETCH':
                    return {
                        'status': 'SUCCESS',
                        'raw_response': response,
                        'message': 'Large email response - use fetch command for parsing'
                    }
                raise
            
        except Exception as e:
            print(f"✗ Error sending command: {e}")
            return None
    
    def authenticate(self):
        """Authenticate using config credentials"""
        if not self.config.PROTON_BRIDGE_USERNAME or not self.config.PROTON_BRIDGE_PASSWORD:
            print("✗ Credentials not configured in .env file")
            return False
        
        response = self.send_command('AUTH', {
            'username': self.config.PROTON_BRIDGE_USERNAME,
            'password': self.config.PROTON_BRIDGE_PASSWORD
        })
        
        if response and response.get('status') == 'SUCCESS':
            data = response.get('data', {})
            if 'session_id' in data:
                self.session_id = data['session_id']
                print(f"✓ Authenticated successfully. Session ID: {self.session_id}")
                return True
            else:
                error = data.get('error', 'Unknown authentication error')
                print(f"✗ Authentication failed: {error}")
        else:
            error = response.get('message', 'Unknown error') if response else 'No response'
            print(f"✗ Authentication failed: {error}")
        
        return False
    
    def list_messages(self, mailbox='INBOX'):
        """List messages in mailbox"""
        if not self.session_id:
            print("✗ Not authenticated. Please run 'auth' first.")
            return None
        
        response = self.send_command('LIST', {
            'session_id': self.session_id,
            'mailbox': mailbox
        })
        
        return response
    
    def fetch_message(self, message_id, mailbox='INBOX'):
        """Fetch specific message"""
        if not self.session_id:
            print("✗ Not authenticated. Please run 'auth' first.")
            return None
        
        response = self.send_command('FETCH', {
            'session_id': self.session_id,
            'message_id': message_id,
            'mailbox': mailbox
        })
        
        return response
    
    def close(self):
        """Close connection"""
        if self.socket:
            self.socket.close()
            self.socket = None
            print("✓ Connection closed")
    
    def repl(self):
        """Interactive REPL"""
        print("IMAP MCP Interactive Client")
        print("Type 'help' for available commands, 'exit' to quit")
        
        while True:
            try:
                command = input("mcp> ").strip()
                if not command:
                    continue
                
                if command.lower() in ['exit', 'quit']:
                    break
                
                elif command.lower() in ['help', '?']:
                    print("Available commands:")
                    print("  auth              - Authenticate with server")
                    print("  list [mailbox]     - List messages in mailbox")
                    print("  fetch <id> [box]  - Fetch specific message (shows headers & body)")
                    print("  connect           - Reconnect to server")
                    print("  status            - Show current status")
                    print("  exit/quit         - Exit client")
                    print("  help/?            - Show this help")
                    print("\nExamples:")
                    print("  list              # List INBOX messages")
                    print("  list Sent         # List Sent items")
                    print("  fetch 1           # Get message ID 1")
                    print("  fetch 5 Sent      # Get message ID 5 from Sent folder")
                
                elif command.lower() == 'auth':
                    self.authenticate()
                
                elif command.lower() == 'connect':
                    self.connect()
                
                elif command.lower() == 'status':
                    print(f"Connected: {self.socket is not None}")
                    print(f"Authenticated: {self.session_id is not None}")
                    print(f"Session ID: {self.session_id or 'None'}")
                
                elif command.lower().startswith('list'):
                    parts = command.split()
                    mailbox = parts[1] if len(parts) > 1 else 'INBOX'
                    response = self.list_messages(mailbox)
                    if response:
                        if response.get('status') == 'SUCCESS':
                            data = response.get('data', {})
                            message_ids = data.get('message_ids', [])
                            print(f"Mailbox: {data.get('mailbox', 'Unknown')}")
                            print(f"Total messages: {data.get('message_count', 0)}")
                            print(f"Message IDs: {', '.join(message_ids[:10])}{'...' if len(message_ids) > 10 else ''}")
                            print(f"Use 'fetch <id>' to get specific email")
                        else:
                            print(json.dumps(response, indent=2))
                
                elif command.lower().startswith('fetch'):
                    parts = command.split()
                    if len(parts) < 2:
                        print("Usage: fetch <message_id> [mailbox]")
                        continue
                    
                    message_id = parts[1]
                    mailbox = parts[2] if len(parts) > 2 else 'INBOX'
                    response = self.fetch_message(message_id, mailbox)
                    if response:
                        if response.get('status') == 'SUCCESS':
                            # Handle both parsed and raw responses
                            if 'raw_response' in response:
                                # Large email response - extract manually
                                raw_response = response['raw_response']
                                print(f"\n✓ FETCH successful! Large email received ({len(raw_response)} chars)")
                                
                                # Extract raw_message from JSON response
                                if '"raw_message": "' in raw_response:
                                    start = raw_response.find('"raw_message": "') + len('"raw_message": "')
                                    end = raw_response.rfind('"}')
                                    if start > 0 and end > start:
                                        raw_message = raw_response[start:end]
                                        
                                        # Parse email headers
                                        if raw_message:
                                            print("\n=== EMAIL HEADERS ===")
                                            headers = {}
                                            lines = raw_message.split('\n')
                                            for line in lines:
                                                if line.strip() == '':
                                                    break  # End of headers
                                                if ':' in line:
                                                    key, value = line.split(':', 1)
                                                    headers[key.strip()] = value.strip()
                                            
                                            for header, value in headers.items():
                                                print(f"{header}: {value}")
                                            
                                            print("\n=== EMAIL BODY (first 200 chars) ===")
                                            # Find body start
                                            body_start = raw_message.find('\n\n') + 2
                                            if body_start > 1:
                                                body = raw_message[body_start:]
                                                print(body[:200] + "..." if len(body) > 200 else body)
                                            else:
                                                print("No body found")
                                        else:
                                            print("No message content received")
                                    else:
                                        print("Could not extract message from response")
                                else:
                                    print("Invalid response format")
                            else:
                                # Normal parsed response
                                data = response.get('data', {})
                                raw_message = data.get('raw_message', '')
                                
                                # Parse email headers
                                if raw_message:
                                    print("\n=== EMAIL HEADERS ===")
                                    headers = {}
                                    lines = raw_message.split('\n')
                                    for line in lines:
                                        if line.strip() == '':
                                            break  # End of headers
                                        if ':' in line:
                                            key, value = line.split(':', 1)
                                            headers[key.strip()] = value.strip()
                                    
                                    for header, value in headers.items():
                                        print(f"{header}: {value}")
                                    
                                    print("\n=== EMAIL BODY (first 200 chars) ===")
                                    # Find body start
                                    body_start = raw_message.find('\n\n') + 2
                                    if body_start > 1:
                                        body = raw_message[body_start:]
                                        print(body[:200] + "..." if len(body) > 200 else body)
                                    else:
                                        print("No body found")
                                else:
                                    print("No message content received")
                        else:
                            print(json.dumps(response, indent=2))
                
                else:
                    print(f"Unknown command: {command}")
                    print("Type 'help' for available commands")
                    
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit")
            except Exception as e:
                print(f"Error: {e}")
        
        self.close()

if __name__ == '__main__':
    client = InteractiveMCPClient()
    client.repl()