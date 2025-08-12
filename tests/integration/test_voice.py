#!/usr/bin/env python3
"""
Test script for voice recognition functionality.
"""

import os
import sys
import logging

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from utils.helpers import start_voice_meeting_scheduling

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_voice_recognition():
    """Test voice recognition functionality."""
    print("=" * 50)
    print("Voice Recognition Test")
    print("=" * 50)
    print()
    
    print("This test will:")
    print("1. Listen for your voice command for 10 seconds")
    print("2. Convert speech to text")
    print("3. Parse the text for meeting details")
    print("4. Display the results")
    print()
    
    print("Example command to say:")
    print("'Schedule a meeting with john@example.com at 2pm tomorrow for 1 hour about project review'")
    print()
    
    input("Press Enter when ready to start listening...")
    print()
    
    try:
        print("Starting voice recognition...")
        result = start_voice_meeting_scheduling()
        
        print("\n" + "=" * 50)
        print("RESULTS:")
        print("=" * 50)
        
        if result["success"]:
            print("✅ Voice recognition successful!")
            print(f"📝 Voice text: {result['text']}")
            
            if "meeting_details" in result:
                print("🎯 Meeting details extracted:")
                details = result["meeting_details"]
                print(f"   Title: {details['title']}")
                print(f"   Participants: {details['participants']}")
                print(f"   Start time: {details['start_datetime']}")
                print(f"   Duration: {details.get('duration', 60)} minutes")
                if details.get('description'):
                    print(f"   Description: {details['description']}")
            else:
                print("⚠️ Could not extract meeting details from voice command")
        else:
            print("❌ Voice recognition failed!")
            print(f"Error: {result['error']}")
            if result.get('text'):
                print(f"Recognized text: {result['text']}")
    
    except Exception as e:
        print(f"❌ Error during voice recognition test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_voice_recognition()
