#!/usr/bin/env python3
"""
MCP IMAP Client - Test client for the MCP IMAP Server
"""

import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def test_imap_server():
    """Test the MCP IMAP server"""
    print("Connecting to MCP IMAP Server...")
    
    try:
        async with streamable_http_client("http://localhost:8080/mcp") as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                # Initialize the connection
                await session.initialize()
                print("✓ Connected to MCP server")
                
                # List available tools
                tools = await session.list_tools()
                print(f"\nAvailable tools ({len(tools.tools)}):")
                for tool in tools.tools:
                    print(f"  - {tool.name}: {tool.description}")
                
                # List available resources
                resources = await session.list_resources()
                print(f"\nAvailable resources ({len(resources.resources)}):")
                for resource in resources.resources:
                    print(f"  - {resource.uri}")
                
                # Test connection
                print("\n--- Testing IMAP Connection ---")
                connect_result = await session.call_tool("connect_imap", {})
                print(f"Connect result: {connect_result.content[0].text if connect_result.content else 'No content'}")
                
                # List mailboxes
                print("\n--- Listing Mailboxes ---")
                mailboxes_result = await session.call_tool("list_mailboxes", {})
                if mailboxes_result.structuredContent:
                    mailboxes = mailboxes_result.structuredContent
                    print(f"Found {len(mailboxes)} mailboxes:")
                    for mb in mailboxes:
                        print(f"  - {mb['name']} ({mb['message_count']} messages, {mb['unread_count']} unread)")
                
                # List messages from INBOX
                print("\n--- Listing Messages from INBOX ---")
                messages_result = await session.call_tool("list_messages", {"mailbox": "INBOX", "limit": 5})
                if messages_result.structuredContent:
                    messages = messages_result.structuredContent
                    print(f"Found {len(messages)} messages:")
                    for msg in messages:
                        print(f"  - {msg['subject']} (from: {msg['from_email']})")
                
                # Get first message details
                if messages_result.structuredContent and len(messages_result.structuredContent) > 0:
                    first_msg = messages_result.structuredContent[0]
                    print(f"\n--- Getting Email Details for: {first_msg['subject']} ---")
                    
                    email_result = await session.call_tool("get_email", {
                        "message_id": first_msg['message_id'],
                        "mailbox": "INBOX"
                    })
                    
                    if email_result.structuredContent:
                        email = email_result.structuredContent
                        print(f"From: {email['from_email']}")
                        print(f"To: {email['to_email']}")
                        print(f"Subject: {email['subject']}")
                        print(f"Date: {email['date']}")
                        print(f"Message-ID: {email['message_id']}")
                
                # Test resource access
                if messages_result.structuredContent and len(messages_result.structuredContent) > 0:
                    first_msg = messages_result.structuredContent[0]
                    print(f"\n--- Getting Full Email Content via Resource ---")
                    
                    resource_content = await session.read_resource(f"imap://email/{first_msg['message_id']}")
                    if resource_content.contents:
                        email_text = resource_content.contents[0].text if hasattr(resource_content.contents[0], 'text') else str(resource_content.contents[0])
                        print(f"Email content length: {len(email_text)} characters")
                        print("First 200 characters:")
                        print(email_text[:200] + "...")
                
                # Disconnect
                print("\n--- Disconnecting ---")
                disconnect_result = await session.call_tool("disconnect_imap", {})
                print(f"Disconnect result: {disconnect_result.content[0].text if disconnect_result.content else 'No content'}")
                
                print("\n✓ All tests completed successfully!")
                
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_imap_server())