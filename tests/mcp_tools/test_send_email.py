"""
Test client for the send email MCP functionality.
"""

import json
from datetime import datetime

def create_send_email_request() -> str:
    """Create a basic send email request."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "send_email",
            "arguments": {
                "to": "recipient@example.com",
                "subject": "Test Email from MCP Server",
                "body": "This is a test email sent via the MCP protocol.\n\nBest regards,\nMCP Server"
            }
        },
        "id": 7
    }
    return json.dumps(request, indent=2)

def create_advanced_send_email_request() -> str:
    """Create an advanced send email request with CC, BCC, and HTML."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "send_email",
            "arguments": {
                "to": "primary@example.com,secondary@example.com",
                "cc": "manager@example.com",
                "bcc": "bcc@example.com",
                "subject": "Project Update - HTML Email",
                "body": "<h2>Project Update</h2><p>Dear team,</p><p>Please find the <strong>latest project update</strong> below:</p><ul><li>Task 1: Completed</li><li>Task 2: In Progress</li><li>Task 3: Pending</li></ul><p>Best regards,<br>Project Manager</p>",
                "is_html": True
            }
        },
        "id": 8
    }
    return json.dumps(request, indent=2)

def create_reply_email_request() -> str:
    """Create a reply email request with thread ID."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "send_email",
            "arguments": {
                "to": "original_sender@example.com",
                "subject": "Re: Original Subject",
                "body": "Thank you for your email. I have reviewed your request and will get back to you within 24 hours.\n\nBest regards",
                "thread_id": "thread_12345abcdef"
            }
        },
        "id": 9
    }
    return json.dumps(request, indent=2)

def main():
    """Test the send email functionality."""
    print("=== MCP Send Email Test ===")
    print()
    
    print("1. Basic Send Email Request:")
    request = create_send_email_request()
    print(request)
    print()
    
    print("2. Advanced Send Email Request (Multiple Recipients, HTML):")
    advanced_request = create_advanced_send_email_request()
    print(advanced_request)
    print()
    
    print("3. Reply Email Request (With Thread ID):")
    reply_request = create_reply_email_request()
    print(reply_request)
    print()
    
    print("This request will:")
    print("- Send emails to specified recipients")
    print("- Support multiple recipients (TO, CC, BCC)")
    print("- Handle both plain text and HTML content")
    print("- Support email threading for replies")
    print("- Validate email addresses")
    print("- Return message ID and delivery status")
    print("- Use Gmail API for reliable delivery")
    print()

if __name__ == "__main__":
    main()
