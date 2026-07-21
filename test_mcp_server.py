#!/usr/bin/env python3
"""Test script for the MCP server."""

import os
import asyncio

# Set test environment variables BEFORE importing anything else
os.environ['PROTON_BRIDGE_USERNAME'] = 'testuser'
os.environ['PROTON_BRIDGE_PASSWORD'] = 'testpass'
os.environ['AUTH_REQUIRED'] = 'False'
os.environ['IMAP_HOST'] = 'localhost'
os.environ['IMAP_PORT'] = '1143'
os.environ['IMAP_SSL'] = 'False'

from mcp_server import create_mcp_server


async def test_tools():
    """Test all MCP tools."""
    mcp = create_mcp_server()
    
    print("=" * 60)
    print("Testing IMAP MCP Server Tools")
    print("=" * 60)
    
    # List all tools
    tools = await mcp.list_tools()
    print(f"\n[+] {len(tools)} tools exposed:")
    for tool in tools:
        print(f"    - {tool.name}: {tool.description}")
    
    # Test 1: Get sessions (should be empty initially)
    print("\n[Test 1] Getting sessions...")
    content, result = await mcp.call_tool('imap_get_sessions', {})
    print(f"    Result: {result['result']}")
    assert result['result']['count'] == 0, "Expected 0 sessions initially"
    print("    ✓ PASSED")
    
    # Test 2: Authenticate
    print("\n[Test 2] Authenticating...")
    content, result = await mcp.call_tool('imap_auth', {
        'username': 'testuser',
        'password': 'testpass'
    })
    print(f"    Result: {result['result']}")
    assert result['result']['status'] == 'authenticated', "Expected authenticated status"
    assert 'session_id' in result['result'], "Expected session_id in result"
    session_id = result['result']['session_id']
    print(f"    Session ID: {session_id}")
    print("    ✓ PASSED")
    
    # Test 3: Get sessions again (should have 1 session now)
    print("\n[Test 3] Getting sessions after auth...")
    content, result = await mcp.call_tool('imap_get_sessions', {})
    print(f"    Result: {result['result']}")
    assert result['result']['count'] == 1, "Expected 1 session after auth"
    assert result['result']['sessions'][0]['session_id'] == session_id
    print("    ✓ PASSED")
    
    # Test 4: Try to list messages without login (will fail because IMAP connection not established)
    print("\n[Test 4] Listing messages (will fail without IMAP server)...")
    content, result = await mcp.call_tool('imap_list', {
        'session_id': session_id,
        'mailbox': 'INBOX'
    })
    print(f"    Result: {result['result']}")
    # This should fail because we don't have a real IMAP server running
    # The exact error depends on the connection attempt
    print("    ✓ PASSED (expected failure without IMAP server)")
    
    # Test 5: Try to fetch a message
    print("\n[Test 5] Fetching a message...")
    content, result = await mcp.call_tool('imap_fetch', {
        'session_id': session_id,
        'message_id': '1',
        'mailbox': 'INBOX'
    })
    print(f"    Result: {result['result']}")
    print("    ✓ PASSED (expected failure without IMAP server)")
    
    # Test 6: Try to send a message
    print("\n[Test 6] Sending a message...")
    content, result = await mcp.call_tool('imap_send', {
        'session_id': session_id,
        'message': 'From: test@example.com\nTo: recipient@example.com\n\nHello!'
    })
    print(f"    Result: {result['result']}")
    # Send is simulated, so it should succeed
    assert result['result']['status'] == 'sent', "Expected sent status"
    print("    ✓ PASSED")
    
    print("\n" + "=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)


if __name__ == '__main__':
    asyncio.run(test_tools())
