#!/usr/bin/env python3
"""
Test script for get_email_details MCP tool.
Tests the JSON-RPC request format for retrieving detailed email information.
"""

import json
import sys
import asyncio
from pathlib import Path

# Add the src directory to Python path
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

async def test_get_email_details():
    """Test the get_email_details MCP tool with different scenarios."""
    
    print("🧪 Testing get_email_details MCP Tool")
    print("=" * 60)
    
    # Test cases
    test_cases = [
        {
            "name": "Basic Email Details",
            "request": {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "get_email_details",
                    "arguments": {
                        "email_id": "1234567890abcdef"
                    }
                }
            },
            "description": "Get basic email details with default settings"
        },
        {
            "name": "Email Details with Headers",
            "request": {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "get_email_details",
                    "arguments": {
                        "email_id": "1234567890abcdef",
                        "include_body": True,
                        "include_headers": True
                    }
                }
            },
            "description": "Get email details including body and headers"
        },
        {
            "name": "Email Without Body",
            "request": {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "get_email_details",
                    "arguments": {
                        "email_id": "abcdef1234567890",
                        "include_body": False,
                        "include_headers": False
                    }
                }
            },
            "description": "Get email metadata only (no body or headers)"
        },
        {
            "name": "Invalid Email ID",
            "request": {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "get_email_details",
                    "arguments": {
                        "email_id": ""
                    }
                }
            },
            "description": "Test error handling with empty email ID"
        },
        {
            "name": "Missing Email ID",
            "request": {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "get_email_details",
                    "arguments": {}
                }
            },
            "description": "Test error handling with missing email_id parameter"
        }
    ]
    
    # Display test cases
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📋 Test Case {i}: {test_case['name']}")
        print(f"Description: {test_case['description']}")
        print("\n📤 JSON-RPC Request:")
        print(json.dumps(test_case['request'], indent=2))
        
        # Show the specific arguments being passed
        args = test_case['request']['params']['arguments']
        print(f"\n🔧 Arguments breakdown:")
        for key, value in args.items():
            print(f"  • {key}: {repr(value)}")
        
        if not args:
            print("  • No arguments provided")
        
        print("\n" + "─" * 60)
    
    print(f"\n✅ Generated {len(test_cases)} test cases for get_email_details tool")
    print("\n📝 Usage Notes:")
    print("• email_id (required): The Gmail message ID to retrieve")
    print("• include_body (optional, default: true): Whether to include email content")
    print("• include_headers (optional, default: false): Whether to include email headers")
    print("• Tool will return formatted email details with metadata")
    print("• Handles attachments, labels, thread info, and read status")
    
    print("\n🔧 To test with real MCP server:")
    print("1. Start the MCP server: python src/mcp_server/mcp_server.py")
    print("2. Send any of the above JSON-RPC requests via stdio")
    print("3. Check that responses include proper email details")

if __name__ == "__main__":
    asyncio.run(test_get_email_details())
