"""
Test client for the hybrid voice schedule meeting MCP functionality.
"""

import json
import sys
import os
from pathlib import Path

# Add the src directory to Python path
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

def create_hybrid_voice_schedule_meeting_request() -> str:
    """Create a hybrid voice schedule meeting request."""
    request = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "hybrid_voice_schedule_meeting",
            "arguments": {
                "emails": ["john@example.com", "team@company.com"],
                "voice_text": "tomorrow at 3:00 p.m. about project development for 1 hour"
            }
        },
        "id": 5
    }
    return json.dumps(request, indent=2)

def test_hybrid_voice_schedule_meeting():
    """Test the hybrid voice schedule meeting functionality."""
    
    print("🎙️ Testing Hybrid Voice Schedule Meeting MCP Tool")
    print("=" * 60)
    print()
    
    # Create the request
    request_json = create_hybrid_voice_schedule_meeting_request()
    
    print("📝 MCP Request:")
    print(request_json)
    print()
    
    print("🎯 Expected Behavior:")
    print("✅ Parse voice text: 'tomorrow at 3:00 p.m. about project development for 1 hour'")
    print("✅ Use provided emails: ['john@example.com', 'team@company.com']")
    print("✅ Extract meeting details:")
    print("   - Title: Project Development")
    print("   - Time: Tomorrow at 3:00 PM")
    print("   - Duration: 60 minutes")
    print("   - Participants: john@example.com, team@company.com")
    print("✅ Schedule meeting in Google Calendar")
    print("✅ Return success confirmation with meeting details")
    print()
    
    print("🔄 Test Variations:")
    test_variations = [
        {
            "emails": ["alice@company.com"],
            "voice_text": "next Monday at 10 a.m. for team planning meeting for 45 minutes"
        },
        {
            "emails": ["bob@example.com", "carol@example.com"],
            "voice_text": "Friday at 2:30 p.m. about budget review"
        },
        {
            "emails": ["manager@company.com"],
            "voice_text": "today at 4 p.m. for quarterly review for 2 hours"
        }
    ]
    
    for i, variation in enumerate(test_variations, 1):
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "hybrid_voice_schedule_meeting",
                "arguments": variation
            },
            "id": 5 + i
        }
        print(f"📋 Variation {i}:")
        print(f"   Emails: {variation['emails']}")
        print(f"   Voice: \"{variation['voice_text']}\"")
        print(f"   JSON: {json.dumps(request)}")
        print()
    
    print("🔧 Prerequisites:")
    print("1. Start the MCP server: python src/mcp_server/mcp_server.py")
    print("2. Ensure Google Calendar authentication is set up")
    print("3. Send the JSON request to the MCP server via stdio")
    print()
    
    print("✨ This tool combines:")
    print("• Pre-filled participant emails (typed in frontend)")
    print("• Voice-to-text for meeting details (time, topic, duration)")
    print("• Natural language parsing for smart scheduling")
    print("• Direct Google Calendar integration")
    print()
    
    print("🎤 Voice Command Examples:")
    voice_examples = [
        "tomorrow at 2 p.m. about project review",
        "next Wednesday at 10:30 a.m. for team standup for 30 minutes",
        "Friday at 3 p.m. regarding budget planning for 1 hour and 30 minutes",
        "today at 1:30 p.m. about client presentation",
        "Monday morning at 9 a.m. for sprint planning"
    ]
    
    for example in voice_examples:
        print(f"   • \"{example}\"")
    
    print()
    print("🏁 Test complete! Send the JSON request to your MCP server to see it in action.")

if __name__ == "__main__":
    test_hybrid_voice_schedule_meeting()
