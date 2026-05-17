#!/usr/bin/env python3
"""
Example of calling MCP IMAP Server using HTTP requests
"""

import asyncio
import httpx
import json


async def call_mcp_server():
    """Example of calling the MCP IMAP server"""
    
    base_url = "http://localhost:8080/mcp"
    
    async with httpx.AsyncClient() as client:
        try:
            # 1. Initialize the MCP session
            print("=== Initializing MCP Session ===")
            init_payload = {
                "jsonrpc": "2.0",
                "method": "initialize",
                "params": {
                    "clientCapabilities": {
                        "tools": True,
                        "resources": True,
                        "prompts": False
                    }
                },
                "id": 1
            }
            
            init_response = await client.post(base_url, json=init_payload)
            init_data = init_response.json()
            print(f"Initialization response: {json.dumps(init_data, indent=2)}")
            
            if init_data.get("error"):
                print(f"Initialization failed: {init_data['error']}")
                return
            
            # 2. List available tools
            print("\n=== Listing Available Tools ===")
            tools_payload = {
                "jsonrpc": "2.0",
                "method": "listTools",
                "params": {},
                "id": 2
            }
            
            tools_response = await client.post(base_url, json=tools_payload)
            tools_data = tools_response.json()
            print(f"Available tools:")
            for tool in tools_data.get("result", {}).get("tools", []):
                print(f"  - {tool['name']}: {tool['description']}")
            
            # 3. Connect to IMAP server
            print("\n=== Connecting to IMAP Server ===")
            connect_payload = {
                "jsonrpc": "2.0",
                "method": "callTool",
                "params": {
                    "toolName": "connect_imap",
                    "arguments": {}
                },
                "id": 3
            }
            
            connect_response = await client.post(base_url, json=connect_payload)
            connect_data = connect_response.json()
            print(f"Connection result: {connect_data.get('result', {}).get('content', [{}])[0].get('text', 'Unknown')}")
            
            # 4. List mailboxes
            print("\n=== Listing Mailboxes ===")
            mailboxes_payload = {
                "jsonrpc": "2.0",
                "method": "callTool",
                "params": {
                    "toolName": "list_mailboxes",
                    "arguments": {}
                },
                "id": 4
            }
            
            mailboxes_response = await client.post(base_url, json=mailboxes_payload)
            mailboxes_data = mailboxes_response.json()
            
            if mailboxes_data.get("result", {}).get("structuredContent"):
                mailboxes = mailboxes_data["result"]["structuredContent"]
                print(f"Found {len(mailboxes)} mailboxes:")
                for mb in mailboxes:
                    print(f"  - {mb['name']} ({mb['message_count']} messages, {mb['unread_count']} unread)")
            
            # 5. List messages from INBOX
            print("\n=== Listing Messages from INBOX ===")
            messages_payload = {
                "jsonrpc": "2.0",
                "method": "callTool",
                "params": {
                    "toolName": "list_messages",
                    "arguments": {
                        "mailbox": "INBOX",
                        "limit": 3
                    }
                },
                "id": 5
            }
            
            messages_response = await client.post(base_url, json=messages_payload)
            messages_data = messages_response.json()
            
            if messages_data.get("result", {}).get("structuredContent"):
                messages = messages_data["result"]["structuredContent"]
                print(f"Found {len(messages)} messages:")
                for msg in messages:
                    print(f"  - {msg['subject']}")
                    print(f"    From: {msg['from_email']}")
                    print(f"    Date: {msg['date']}")
                    print(f"    ID: {msg['message_id']}")
                    print()
                
                # 6. Get first message details
                if messages:
                    first_msg = messages[0]
                    print(f"=== Getting Details for: {first_msg['subject']} ===")
                    
                    email_payload = {
                        "jsonrpc": "2.0",
                        "method": "callTool",
                        "params": {
                            "toolName": "get_email",
                            "arguments": {
                                "message_id": first_msg['message_id'],
                                "mailbox": "INBOX"
                            }
                        },
                        "id": 6
                    }
                    
                    email_response = await client.post(base_url, json=email_payload)
                    email_data = email_response.json()
                    
                    if email_data.get("result", {}).get("structuredContent"):
                        email = email_data["result"]["structuredContent"]
                        print(f"From: {email['from_email']}")
                        print(f"To: {email['to_email']}")
                        print(f"Subject: {email['subject']}")
                        print(f"Date: {email['date']}")
                        print(f"Message-ID: {email['message_id']}")
            
            # 7. Access email content via resource
            if messages_data.get("result", {}).get("structuredContent"):
                first_msg = messages_data["result"]["structuredContent"][0]
                print(f"\n=== Getting Full Email Content via Resource ===")
                
                resource_url = f"{base_url}/resource/imap://email/{first_msg['message_id']}"
                resource_response = await client.get(resource_url)
                email_content = resource_response.text
                
                print(f"Email content length: {len(email_content)} characters")
                print("First 300 characters:")
                print(email_content[:300] + "...")
            
            # 8. Disconnect
            print("\n=== Disconnecting ===")
            disconnect_payload = {
                "jsonrpc": "2.0",
                "method": "callTool",
                "params": {
                    "toolName": "disconnect_imap",
                    "arguments": {}
                },
                "id": 7
            }
            
            disconnect_response = await client.post(base_url, json=disconnect_payload)
            disconnect_data = disconnect_response.json()
            print(f"Disconnect result: {disconnect_data.get('result', {}).get('content', [{}])[0].get('text', 'Unknown')}")
            
            print("\n✅ All MCP calls completed successfully!")
            
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(call_mcp_server())