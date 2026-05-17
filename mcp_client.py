#!/usr/bin/env python3
"""
MCP Client - Simple client to interact with IMAP MCP Server
"""

import socket
import json
import sys
from config import Config

class MCPClient:
    def __init__(self, host='localhost', port=8080):
        self.host = host
        self.port = port
        self.socket = None
        self.session_id = None
        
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
            
            # Receive response
            response = self.socket.recv(4096).decode()
            return json.loads(response)
            
        except Exception as e:
            print(f"✗ Error sending command: {e}")
            return None
    
    def authenticate(self, username, password):
        """Authenticate with MCP server"""
        response = self.send_command('AUTH', {
            'username': username,
            'password': password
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
            print("✗ Not authenticated. Please authenticate first.")
            return None
        
        response = self.send_command('LIST', {
            'session_id': self.session_id,
            'mailbox': mailbox
        })
        
        return response
    
    def fetch_message(self, message_id, mailbox='INBOX'):
        """Fetch specific message"""
        if not self.session_id:
            print("✗ Not authenticated. Please authenticate first.")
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

def main():
    """Command line interface for MCP client"""
    if len(sys.argv) < 2:
        print("Usage: python mcp_client.py <command> [args]")
        print("Commands:")
        print("  auth <username> <password> - Authenticate")
        print("  list [mailbox] - List messages")
        print("  fetch <message_id> [mailbox] - Fetch message")
        return
    
    client = MCPClient()
    
    command = sys.argv[1]
    
    if command == 'auth' and len(sys.argv) >= 4:
        username = sys.argv[2]
        password = sys.argv[3]
        client.authenticate(username, password)
    
    elif command == 'list':
        mailbox = sys.argv[2] if len(sys.argv) >= 3 else 'INBOX'
        response = client.list_messages(mailbox)
        print("Response:", json.dumps(response, indent=2))
    
    elif command == 'fetch' and len(sys.argv) >= 3:
        message_id = sys.argv[2]
        mailbox = sys.argv[3] if len(sys.argv) >= 4 else 'INBOX'
        response = client.fetch_message(message_id, mailbox)
        print("Response:", json.dumps(response, indent=2))
    
    else:
        print(f"Unknown command: {command}")
    
    client.close()

if __name__ == '__main__':
    main()