#!/usr/bin/env python3
"""
Test script for search_emails MCP tool.
Tests the JSON-RPC request format for searching emails with Gmail query syntax.
"""

import json
import sys
import asyncio
from pathlib import Path

# Add the src directory to Python path
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

async def test_search_emails():
    """Test the search_emails MCP tool with different scenarios."""
    
    print("🔍 Testing search_emails MCP Tool")
    print("=" * 60)
    
    # Test cases
    test_cases = [
        {
            "name": "Basic Search Query",
            "request": {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": "from:example@email.com"
                    }
                }
            },
            "description": "Search emails from a specific sender"
        },
        {
            "name": "Subject and Date Range Search",
            "request": {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": "subject:meeting after:2024/01/01",
                        "max_results": 10
                    }
                }
            },
            "description": "Search for meeting emails after a specific date"
        },
        {
            "name": "Unread Emails with Attachments",
            "request": {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": "is:unread has:attachment",
                        "max_results": 50,
                        "include_spam_trash": False
                    }
                }
            },
            "description": "Find unread emails with attachments"
        },
        {
            "name": "Complex Query with Multiple Filters",
            "request": {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": "(from:boss@company.com OR from:manager@company.com) subject:urgent -in:trash",
                        "max_results": 25
                    }
                }
            },
            "description": "Search urgent emails from specific senders, excluding trash"
        },
        {
            "name": "Include Spam and Trash",
            "request": {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": "subject:payment",
                        "max_results": 15,
                        "include_spam_trash": True
                    }
                }
            },
            "description": "Search payment emails including spam and trash folders"
        },
        {
            "name": "Date Range Search",
            "request": {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": "after:2024/08/01 before:2024/08/31 in:inbox"
                    }
                }
            },
            "description": "Search inbox emails from August 2024"
        },
        {
            "name": "Empty Query Error",
            "request": {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "query": ""
                    }
                }
            },
            "description": "Test error handling with empty query"
        },
        {
            "name": "Missing Query Parameter",
            "request": {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {
                    "name": "search_emails",
                    "arguments": {
                        "max_results": 10
                    }
                }
            },
            "description": "Test error handling with missing query parameter"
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
    
    print(f"\n✅ Generated {len(test_cases)} test cases for search_emails tool")
    print("\n📝 Usage Notes:")
    print("• query (required): Gmail search query using Gmail syntax")
    print("• max_results (optional, default: 20): Number of emails to return (1-100)")
    print("• include_spam_trash (optional, default: false): Include spam/trash folders")
    print("• Supports all Gmail query operators: from:, to:, subject:, has:, is:, in:, after:, before:")
    print("• Tool returns formatted list with email metadata and search tips")
    
    print("\n🔍 Gmail Search Examples:")
    print("• from:sender@email.com - Emails from specific sender")
    print("• to:me subject:meeting - Emails to you with 'meeting' in subject")
    print("• is:unread has:attachment - Unread emails with attachments")
    print("• after:2024/01/01 before:2024/12/31 - Emails in date range")
    print("• in:inbox -in:spam - Inbox emails excluding spam")
    print("• (urgent OR important) -in:trash - Urgent or important, not in trash")
    
    print("\n🔧 To test with real MCP server:")
    print("1. Start the MCP server: python src/mcp_server/mcp_server.py")
    print("2. Send any of the above JSON-RPC requests via stdio")
    print("3. Check that responses include proper search results")

if __name__ == "__main__":
    asyncio.run(test_search_emails())
