#!/usr/bin/env python3
"""
Message Handlers for IMAP MCP Server
Handles email listing, fetching, and sending operations
"""

import logging
from typing import Dict, Any, List

class MessageHandler:
    def __init__(self, server):
        self.server = server
        self.logger = logging.getLogger('MessageHandler')
    
    def handle_list(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle LIST command - list mailboxes/messages"""
        self.server.logger.info("handle_list called")
        session_id = data.get('session_id')
        mailbox = data.get('mailbox', 'INBOX')
        
        # Validate session using the server's shared auth handler
        if not self.server.auth_handler.validate_session(session_id):
            return {'error': 'Invalid or unauthenticated session'}
        
        try:
            # Ensure IMAP connection
            self.server.logger.info("About to call connect_imap")
            connect_result = self.server.connect_imap()
            self.server.logger.info(f"connect_imap returned: {connect_result}")
            if not connect_result:
                return {'error': 'Failed to connect to IMAP server'}
            
            # Simple approach: just try the operation and handle errors
            try:
                # Try to select the mailbox first
                result, _ = self.server.imap_client.select(mailbox)
                if result != 'OK':
                        return {'error': f'Failed to select mailbox: {mailbox}'}
            except Exception as e:
                # If we get an error about already being selected, that's fine - try the operation anyway
                if 'command SELECT illegal in state' not in str(e):
                    self.server.logger.error(f"IMAP select error in {command}: {str(e)}")
                    return {'error': f'IMAP operation failed: {str(e)}'}
                # If we're already selected, proceed with the operation
            
            # Search for messages
            result, messages = self.server.imap_client.search(None, 'ALL')
            if result != 'OK':
                return {'error': 'Failed to search messages'}
            
            # Ensure message_ids is a string (not bytes)
            if isinstance(messages[0], bytes):
                message_ids = messages[0].decode().split()
            else:
                message_ids = messages[0].split()
            
            return {
                'mailbox': mailbox,
                'message_count': len(message_ids),
                'message_ids': message_ids
            }
        
        except Exception as e:
            self.logger.error(f"Failed to list messages: {e}")
            return {'error': f'Failed to list messages: {str(e)}'}
    
    def handle_fetch(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle FETCH command - fetch specific message"""
        session_id = data.get('session_id')
        message_id = data.get('message_id')
        mailbox = data.get('mailbox', 'INBOX')
        
        # Validate session using the server's shared auth handler
        if not self.server.auth_handler.validate_session(session_id):
            return {'error': 'Invalid or unauthenticated session'}
        
        if not message_id:
            return {'error': 'Message ID required'}
        
        try:
            # Ensure IMAP connection
            self.server.logger.info("About to call connect_imap in FETCH")
            connect_result = self.server.connect_imap()
            self.server.logger.info(f"connect_imap returned in FETCH: {connect_result}")
            if not connect_result:
                return {'error': 'Failed to connect to IMAP server'}
            
            # Simple approach: just try the operation and handle errors
            try:
                # Try to select the mailbox first
                result, _ = self.server.imap_client.select(mailbox)
                if result != 'OK':
                        return {'error': f'Failed to select mailbox: {mailbox}'}
            except Exception as e:
                # If we get an error about already being selected, that's fine - try the operation anyway
                if 'command SELECT illegal in state' not in str(e):
                    self.server.logger.error(f"IMAP select error in FETCH: {str(e)}")
                    return {'error': f'IMAP operation failed: {str(e)}'}
                # If we're already selected, proceed with the operation
            
            # Fetch message
            result, message_data = self.server.imap_client.fetch(message_id, '(RFC822)')
            if result != 'OK':
                return {'error': 'Failed to fetch message'}
            
            # Parse message data (simplified)
            raw_message = message_data[0][1]
            # Escape newlines and quotes for JSON compatibility
            raw_message_str = raw_message.decode()
            raw_message_str = raw_message_str.replace('\n', '\\n')
            raw_message_str = raw_message_str.replace('\r', '\\r')
            raw_message_str = raw_message_str.replace('"', '\\"')
            return {
                'message_id': message_id,
                'raw_message': raw_message_str
            }
        
        except Exception as e:
            self.logger.error(f"Failed to fetch message: {e}")
            return {'error': f'Failed to fetch message: {str(e)}'}
    
    def handle_send(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle SEND command - send new message"""
        session_id = data.get('session_id')
        message_data = data.get('message')
        
        # Validate session using the server's shared auth handler
        if not self.server.auth_handler.validate_session(session_id):
            return {'error': 'Invalid or unauthenticated session'}
        
        if not message_data:
            return {'error': 'Message data required'}
        
        try:
            # Here you would implement actual message sending
            # This is a placeholder for the actual implementation
            self.logger.info(f"Message sent (simulated): {len(message_data)} bytes")
            return {
                'status': 'sent',
                'message': 'Message sent successfully (simulated)',
                'message_id': 'simulated_id_123'
            }
        
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
            return {'error': f'Failed to send message: {str(e)}'}