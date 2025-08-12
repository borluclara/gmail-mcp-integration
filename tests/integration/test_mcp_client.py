"""
Test client for the MCP server to verify JSON-RPC 2.0 protocol implementation.
"""

import asyncio
import json
import sys
import os
from datetime import datetime, timedelta

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from mcp_server.mcp_protocol import JSONRPCRequest, JSONRPCResponse, JSONRPCProtocol

class MCPTestClient:
    """Simple test client for MCP server."""
    
    def __init__(self):
        self.protocol = JSONRPCProtocol()
    
    def create_initialize_request(self) -> str:
        """Create an MCP initialize request."""
        request = JSONRPCRequest(
            method="initialize",
            params={
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "clientInfo": {
                    "name": "test-client",
                    "version": "1.0.0"
                }
            },
            id=1
        )
        return json.dumps(request.to_dict(), indent=2)
    
    def create_list_tools_request(self) -> str:
        """Create a list tools request."""
        request = JSONRPCRequest(
            method="tools/list",
            id=2
        )
        return json.dumps(request.to_dict(), indent=2)
    
    def create_schedule_meeting_request(self) -> str:
        """Create a schedule meeting request."""
        # Tomorrow at 2 PM
        tomorrow = datetime.now() + timedelta(days=1)
        meeting_time = tomorrow.replace(hour=14, minute=0, second=0, microsecond=0)
        
        request = JSONRPCRequest(
            method="tools/call",
            params={
                "name": "schedule_meeting",
                "arguments": {
                    "request": f"Schedule meeting with john@example.com at {meeting_time.strftime('%Y-%m-%d 2:00 PM')} for 1 hour about project review"
                }
            },
            id=3
        )
        return json.dumps(request.to_dict(), indent=2)
    
    def parse_response(self, response_text: str) -> dict:
        """Parse a JSON-RPC response."""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            return {"error": f"Invalid JSON: {e}"}

def main():
    """Main test function."""
    client = MCPTestClient()
    
    print("=== MCP Test Client ===")
    print()
    
    # Test 1: Initialize request
    print("1. Initialize Request:")
    init_request = client.create_initialize_request()
    print(init_request)
    print()
    
    # Test 2: List tools request  
    print("2. List Tools Request:")
    list_tools_request = client.create_list_tools_request()
    print(list_tools_request)
    print()
    
    # Test 3: Schedule meeting request
    print("3. Schedule Meeting Request:")
    schedule_request = client.create_schedule_meeting_request()
    print(schedule_request)
    print()
    
    print("=== Protocol Tests Complete ===")
    print("These requests can be sent to the MCP server to test functionality.")

if __name__ == "__main__":
    main()
