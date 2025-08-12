# Voice-Based Meeting Scheduling

## Overview

The Gmail MCP Integration now supports voice-based meeting scheduling! Users can speak their meeting requests naturally, and the system will:

1. **Listen** to voice commands using speech recognition
2. **Convert** speech to text using Google's speech recognition service
3. **Parse** the text to extract meeting details (participants, time, duration, etc.)
4. **Schedule** the meeting in Google Calendar

## Features

### Voice Recognition
- Uses Python's `speechrecognition` library
- Supports Google's speech recognition API
- Configurable listening duration (default: 10 seconds)
- Automatic ambient noise adjustment

### Natural Language Processing
- Parses voice commands for meeting details
- Extracts participants, time, duration, and subject
- Handles various time formats and natural language

### MCP Integration
- New `voice_schedule_meeting` tool
- Seamless integration with existing MCP server
- Returns structured meeting data

## Setup

### Prerequisites
1. **Microphone**: Working microphone connected to your computer
2. **Internet Connection**: Required for Google's speech recognition service
3. **Dependencies**: Already installed via `requirements.txt`

### Required Packages
```bash
pip install speechrecognition pyaudio
```

### Testing Voice Recognition
Run the test script to verify your setup:
```bash
python test_voice.py
```

## Usage

### Via MCP Server
The voice scheduling tool is available as an MCP tool:

```json
{
  "tool": "voice_schedule_meeting",
  "parameters": {
    "listen_duration": 10  // optional, seconds to listen
  }
}
```

### Via Demo Frontend
1. Navigate to the MCP Demo page
2. Click "Test Voice Tool" 
3. Speak your meeting request when prompted
4. The meeting will be scheduled automatically

### Voice Command Examples

**Basic Meeting:**
> "Schedule a meeting with john@example.com at 2pm tomorrow"

**Detailed Meeting:**
> "Schedule a meeting with john@example.com and jane@example.com at 2pm tomorrow for 1 hour about project review"

**Meeting with Location:**
> "Schedule a meeting with team@company.com at 3pm on Friday for 30 minutes about budget planning in conference room A"

## Technical Implementation

### Voice Recognition Flow
1. **Initialize**: Set up microphone and speech recognizer
2. **Listen**: Capture audio for specified duration
3. **Process**: Convert speech to text using Google API
4. **Parse**: Extract meeting details from text
5. **Schedule**: Create calendar event

### Error Handling
- **No microphone**: Graceful fallback with error message
- **No speech detected**: Timeout handling
- **Unclear audio**: Recognition failure handling
- **Invalid meeting details**: Parsing error handling

### Code Structure

#### Core Functions
- `listen_for_voice_command()`: Captures and processes voice input
- `process_voice_meeting_request()`: Parses voice text for meeting details
- `start_voice_meeting_scheduling()`: Main orchestration function

#### MCP Integration
- `voice_schedule_meeting` tool in MCP server
- Integrated with existing calendar service
- Returns structured meeting data

## Troubleshooting

### Common Issues

**"Speech recognition not available"**
- Ensure microphone is connected
- Check PyAudio installation
- Verify permissions for microphone access

**"Could not understand audio"**
- Speak clearly and close to microphone
- Reduce background noise
- Try speaking slower

**"Could not extract meeting details"**
- Use complete sentences with participants and time
- Include email addresses for participants
- Specify clear time references

### Testing Commands
```bash
# Test voice recognition
python test_voice.py

# Test MCP server
python -m src.mcp_server.main

# Test demo frontend
cd src/demo_frontend && python main.py
```

## Integration Examples

### Python Usage
```python
from utils.helpers import start_voice_meeting_scheduling

# Start voice recognition
result = start_voice_meeting_scheduling()

if result["success"]:
    meeting_details = result["meeting_details"]
    print(f"Meeting: {meeting_details['title']}")
    print(f"Participants: {meeting_details['participants']}")
    print(f"Time: {meeting_details['start_datetime']}")
```

### MCP Tool Call
```json
{
  "method": "tools/call",
  "params": {
    "name": "voice_schedule_meeting",
    "arguments": {
      "listen_duration": 10
    }
  }
}
```

## Privacy & Security

- **Audio Processing**: Audio is processed locally and via Google's API
- **No Audio Storage**: Audio is not stored permanently
- **API Usage**: Uses Google's speech recognition service
- **Permissions**: Requires microphone access

## Future Enhancements

- **Offline Recognition**: Add offline speech recognition
- **Multiple Languages**: Support for different languages
- **Voice Commands**: Add more voice commands (cancel, reschedule, etc.)
- **Voice Feedback**: Audio confirmation of scheduled meetings
- **Custom Wake Words**: Add wake word detection

## Example Output

```json
{
  "success": true,
  "text": "Schedule a meeting with john@example.com at 2pm tomorrow for 1 hour about project review",
  "meeting_details": {
    "title": "Project Review Meeting",
    "participants": ["john@example.com"],
    "start_datetime": "2024-01-20T14:00:00",
    "duration": 60,
    "description": "Project review meeting scheduled via voice command"
  },
  "message": "Meeting scheduled successfully via voice command!"
}
```

The voice-based meeting scheduling feature makes the Gmail MCP Integration even more powerful and user-friendly, enabling hands-free meeting management!
