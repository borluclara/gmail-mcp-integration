"""
Test the draft email response functionality specifically.
"""

import asyncio
import json
import sys
import os
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from mcp_server.mcp_protocol import JSONRPCRequest

def create_draft_email_response_request() -> str:
    """Create a draft email response request."""
    request = JSONRPCRequest(
        method="tools/call",
        params={
            "name": "draft_email_response",
            "arguments": {
                "email_id": "sample_email_id_123",
                "response_type": "professional",
                "custom_instruction": "Please include a thank you note and mention that I will follow up within 24 hours."
            }
        },
        id=4
    )
    return json.dumps(request.to_dict(), indent=2)

def create_draft_email_decline_request() -> str:
    """Create a draft email decline response request."""
    request = JSONRPCRequest(
        method="tools/call",
        params={
            "name": "draft_email_response",
            "arguments": {
                "email_id": "sample_email_id_456",
                "response_type": "decline",
                "custom_instruction": "Unfortunately, I have a scheduling conflict during that time period."
            }
        },
        id=5
    )
    return json.dumps(request.to_dict(), indent=2)

def main():
    """Test draft email response requests."""
    print("=== Draft Email Response MCP Test ===")
    print()
    
    print("1. Professional Response with Custom Instruction:")
    professional_request = create_draft_email_response_request()
    print(professional_request)
    print()
    
    print("2. Decline Response with Custom Instruction:")
    decline_request = create_draft_email_decline_request()
    print(decline_request)
    print()
    
    print("=== Draft Email Response Tests Complete ===")
    print("These JSON-RPC 2.0 requests can be sent to the MCP server to test draft email functionality.")

if __name__ == "__main__":
    main()
