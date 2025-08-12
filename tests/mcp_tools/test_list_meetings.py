"""
Test client for the list upcoming meetings MCP functionality.
"""

import json
from datetime import datetime, timedelta

def create_list_meetings_request() -> str:
    """Create a list upcoming meetings request."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "list_upcoming_meetings",
            "arguments": {
                "max_results": 10,
                "days_ahead": 7
            }
        },
        "id": 4
    }
    return json.dumps(request, indent=2)

def main():
    """Test the list upcoming meetings functionality."""
    print("=== MCP List Upcoming Meetings Test ===")
    print()
    
    print("List Upcoming Meetings Request:")
    request = create_list_meetings_request()
    print(request)
    print()
    
    print("This request will:")
    print("- List up to 10 upcoming meetings")
    print("- Look ahead 7 days from today")
    print("- Show meeting details including:")
    print("  * Title and time")
    print("  * Participants")
    print("  * Location (if available)")
    print("  * Google Meet links (if available)")
    print()

if __name__ == "__main__":
    main()
