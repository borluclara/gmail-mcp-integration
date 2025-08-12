#!/usr/bin/env python3
"""
Test script for mark_emails_read MCP tool.
Tests the JSON-RPC request format for marking emails as read.
"""

import json
import sys
import asyncio
from pathlib import Path

# Add the src directory to Python path
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

async def test_mark_emails_read():
    """Test the mark_emails_read MCP tool with different scenarios."""
    
    print("✅ Testing mark_emails_read MCP Tool")
    print("=" * 60)
    
    # Test cases
    test_cases = [
        {
            "name": "Mark Single Email as Read",
            "request": {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": ["1234567890abcdef"]
                    }
                }
            },
            "description": "Mark a single email as read"
        },
        {
            "name": "Mark Multiple Emails as Read",
            "request": {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": [
                            "1234567890abcdef",
                            "abcdef1234567890",
                            "fedcba0987654321"
                        ]
                    }
                }
            },
            "description": "Mark multiple emails as read at once"
        },
        {
            "name": "Mark Entire Thread as Read",
            "request": {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": ["1234567890abcdef"],
                        "mark_thread": True
                    }
                }
            },
            "description": "Mark entire email thread as read"
        },
        {
            "name": "Mark Multiple Threads as Read",
            "request": {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": [
                            "1234567890abcdef",
                            "abcdef1234567890"
                        ],
                        "mark_thread": True
                    }
                }
            },
            "description": "Mark multiple email threads as read"
        },
        {
            "name": "Single Email ID as String",
            "request": {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": "1234567890abcdef"
                    }
                }
            },
            "description": "Mark single email using string instead of array"
        },
        {
            "name": "Empty Email IDs List",
            "request": {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": []
                    }
                }
            },
            "description": "Test error handling with empty email IDs list"
        },
        {
            "name": "Missing Email IDs Parameter",
            "request": {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "mark_thread": False
                    }
                }
            },
            "description": "Test error handling with missing email_ids parameter"
        },
        {
            "name": "Mixed Valid and Invalid IDs",
            "request": {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {
                    "name": "mark_emails_read",
                    "arguments": {
                        "email_ids": [
                            "1234567890abcdef",
                            "",
                            "abcdef1234567890",
                            "   ",
                            "fedcba0987654321"
                        ],
                        "mark_thread": False
                    }
                }
            },
            "description": "Test handling of mixed valid and invalid email IDs"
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
            if key == 'email_ids' and isinstance(value, list):
                print(f"  • {key}: {len(value)} email ID(s)")
                for j, email_id in enumerate(value):
                    print(f"    [{j+1}] {repr(email_id)}")
            else:
                print(f"  • {key}: {repr(value)}")
        
        if not args:
            print("  • No arguments provided")
        
        print("\n" + "─" * 60)
    
    print(f"\n✅ Generated {len(test_cases)} test cases for mark_emails_read tool")
    print("\n📝 Usage Notes:")
    print("• email_ids (required): List of Gmail message IDs to mark as read")
    print("• mark_thread (optional, default: false): Mark entire email threads")
    print("• Supports both individual emails and thread-wide marking")
    print("• Returns detailed success/failure report for each email")
    print("• Can handle single string or array of email IDs")
    
    print("\n🔧 Workflow Examples:")
    print("1. Use search_emails to find unread emails:")
    print("   query: 'is:unread' -> get email IDs")
    print("2. Use mark_emails_read with the IDs:")
    print("   email_ids: ['id1', 'id2', 'id3']")
    print("3. Verify with get_email_details or search again")
    
    print("\n💡 Tips:")
    print("• Use mark_thread: true for conversation-style emails")
    print("• Process emails in batches for better performance")
    print("• Check the success/failure report for error handling")
    print("• Invalid or already-read emails will be reported as failed")
    
    print("\n🔧 To test with real MCP server:")
    print("1. Start the MCP server: python src/mcp_server/mcp_server.py")
    print("2. Send any of the above JSON-RPC requests via stdio")
    print("3. Check that responses include proper success/failure details")

if __name__ == "__main__":
    asyncio.run(test_mark_emails_read())
