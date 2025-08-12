"""
Test client for the summarize unread emails MCP functionality.
"""

import json
from datetime import datetime

def create_summarize_emails_request() -> str:
    """Create a summarize unread emails request."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "summarize_unread_emails",
            "arguments": {
                "max_emails": 20,
                "include_spam": False
            }
        },
        "id": 5
    }
    return json.dumps(request, indent=2)

def create_summarize_emails_request_with_spam() -> str:
    """Create a summarize unread emails request including spam."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "summarize_unread_emails",
            "arguments": {
                "max_emails": 10,
                "include_spam": True
            }
        },
        "id": 6
    }
    return json.dumps(request, indent=2)

def main():
    """Test the summarize unread emails functionality."""
    print("=== MCP Summarize Unread Emails Test ===")
    print()
    
    print("1. Basic Summarize Request:")
    request = create_summarize_emails_request()
    print(request)
    print()
    
    print("2. Summarize with Spam Included:")
    request_with_spam = create_summarize_emails_request_with_spam()
    print(request_with_spam)
    print()
    
    print("This request will:")
    print("- Get up to 20 unread emails (excluding spam by default)")
    print("- Categorize emails into important/urgent vs regular")
    print("- Show email summaries with:")
    print("  * Sender and subject")
    print("  * Date and preview snippet")
    print("  * Email categorization")
    print("- Provide summary statistics")
    print("- Use Gmail search query: 'is:unread -in:spam'")
    print()

if __name__ == "__main__":
    main()
