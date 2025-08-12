# Gmail MCP Server - Proper Protocol Implementation

This is a properly implemented MCP (Model Context Protocol) server with JSON-RPC 2.0 protocol handling for Gmail and Calendar integration.

## What's New

This implementation includes:

1. **Proper MCP Protocol Handling**: Full JSON-RPC 2.0 protocol implementation
2. **Standard MCP Initialization**: Proper session setup and tool registration
3. **Protocol Compliance**: Follows MCP specification exactly
4. **Better Error Handling**: Comprehensive error handling and logging

## Features

### 1. Schedule Meeting (Implemented)
- Natural language meeting scheduling
- Google Calendar integration
- Automatic Google Meet link generation
- Email invitations to participants
- Proper timezone handling

### 2. Draft Email Response (Implemented)
- Draft responses to specific emails using email ID
- Multiple response types: accept, decline, question, acknowledge, professional, brief, detailed
- Custom instruction support for personalized responses
- Automatic email threading
- Draft saved to Gmail drafts folder

### 3. List Upcoming Meetings (Implemented)
- List upcoming calendar meetings and events
- Configurable number of results (1-50)
- Configurable time range (1-30 days ahead)
- Shows meeting details: title, time, participants, location
- Displays Google Meet links when available
- Proper formatting with emojis and structure

### 4. Summarize Unread Emails (Implemented)
- Get summary of all unread emails in inbox
- Configurable number of emails to process (1-100)
- Option to include/exclude spam folder
- Categorizes emails into important/urgent vs regular
- Shows sender, subject, date, and preview snippet
- Provides summary statistics and email count

### 5. Send Email (Implemented)
- Send emails to one or more recipients
- Support for multiple recipients (TO, CC, BCC)
- Plain text and HTML content support
- Email threading for replies with thread ID
- Email address validation
- Message ID and delivery status tracking

### 6. Get Email Details (Implemented)
- Retrieve detailed information about a specific email using message ID
- Include/exclude email body content (configurable)
- Include/exclude email headers (configurable)
- Shows complete email metadata: sender, recipients, subject, date
- Displays thread ID, labels, read status
- Lists attachments with names and sizes
- Provides email snippet/preview when body not included
- Comprehensive error handling for invalid email IDs

### 7. Search Emails (Implemented)
- Search emails using Gmail's powerful query syntax
- Support for all Gmail search operators (from:, to:, subject:, has:, is:, in:, after:, before:)
- Configurable number of results (1-100)
- Option to include/exclude spam and trash folders
- Returns formatted list with email metadata
- Shows read status, attachments, labels for each result
- Provides search tips and examples
- Handles complex queries with multiple filters and boolean operators

### 8. Mark Emails Read (Implemented)
- Mark one or more emails as read using message IDs
- Support for marking individual emails or entire threads
- Batch processing for multiple emails at once
- Detailed success/failure reporting for each email
- Handles invalid or already-read emails gracefully
- Support for both string and array input formats
- Integration with Gmail API for reliable status updates

### 9. Hybrid Voice Schedule Meeting (Implemented)
- Schedule meetings using combination of typed emails and voice commands
- Frontend performs speech recognition, passes transcript to MCP tool
- Natural language parsing of voice commands for meeting details
- Pre-filled participant emails (typed in UI) combined with voice scheduling
- Smart time and date extraction from voice text
- Duration parsing with default to 1 hour if not specified
- Topic/subject extraction from voice commands
- Direct Google Calendar integration with meeting creation
- Comprehensive error handling for voice parsing failures

## Architecture

### Core Components

1. **`mcp_protocol.py`**: Core MCP protocol implementation
   - JSON-RPC 2.0 request/response handling
   - MCP server initialization
   - Tool registration system

2. **`mcp_server.py`**: Gmail-specific MCP server
   - Tool implementations
   - Service integration
   - Authentication handling

3. **`tools.py`**: Tool definitions (kept from original)
   - Tool schemas and descriptions

## Usage

### Starting the Server

```bash
# Using PowerShell
.\start_new_mcp_server.ps1

# Using Command Prompt
start_new_mcp_server.bat

# Direct Python execution
python src\mcp_server\mcp_server.py
```

### Testing

Run the test client to verify JSON-RPC formatting:

```bash
python test_mcp_client.py
```

## JSON-RPC 2.0 Protocol Examples

### Initialize Request
```json
{
  "jsonrpc": "2.0",
  "method": "initialize",
  "params": {
    "protocolVersion": "2024-11-05",
    "capabilities": {"tools": {}},
    "clientInfo": {"name": "client", "version": "1.0.0"}
  },
  "id": 1
}
```

### Schedule Meeting Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "schedule_meeting",
    "arguments": {
      "request": "Schedule meeting with john@example.com at 2pm tomorrow for 1 hour about project review"
    }
  },
  "id": 3
}
```

### Draft Email Response Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "draft_email_response",
    "arguments": {
      "email_id": "sample_email_id_123",
      "response_type": "professional",
      "custom_instruction": "Please include a thank you note and mention that I will follow up within 24 hours."
    }
  },
  "id": 4
}
```

### List Upcoming Meetings Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "list_upcoming_meetings",
    "arguments": {
      "max_results": 10,
      "days_ahead": 7
    }
  },
  "id": 5
}
```

### Summarize Unread Emails Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "summarize_unread_emails",
    "arguments": {
      "max_emails": 20,
      "include_spam": false
    }
  },
  "id": 6
}
```

### Send Email Request
```json
{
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
```

### Get Email Details Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "get_email_details",
    "arguments": {
      "email_id": "1234567890abcdef",
      "include_body": true,
      "include_headers": false
    }
  },
  "id": 8
}
```

### Search Emails Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "search_emails",
    "arguments": {
      "query": "from:example@email.com subject:meeting after:2024/01/01",
      "max_results": 20,
      "include_spam_trash": false
    }
  },
  "id": 9
}
```

### Mark Emails Read Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "mark_emails_read",
    "arguments": {
      "email_ids": ["1234567890abcdef", "abcdef1234567890"],
      "mark_thread": false
    }
  },
  "id": 10
}
```

### Hybrid Voice Schedule Meeting Request
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "hybrid_voice_schedule_meeting",
    "arguments": {
      "emails": ["john@example.com", "team@company.com"],
      "voice_text": "tomorrow at 3:00 p.m. about project development for 1 hour"
    }
  },
  "id": 11
}
```

## Authentication

Make sure you have:
1. Google OAuth credentials in `config/credentials.json`
2. Valid authentication token (run demo frontend first if needed)
3. Required environment variables set

## Protocol Compliance

This implementation properly follows the MCP specification:

- ✅ JSON-RPC 2.0 protocol
- ✅ Proper initialization handshake
- ✅ Tool registration and discovery
- ✅ Error handling with standard codes
- ✅ Stdio transport support

## Next Steps

To add more tools:
1. Define tool schema in `tools.py`
2. Register tool in `mcp_server.py` `_register_tools()` method
3. Implement handler method following the pattern

## Files Created/Modified

- **New**: `src/mcp_server/mcp_protocol.py` - Core MCP protocol
- **New**: `src/mcp_server/mcp_server.py` - Gmail MCP server  
- **Updated**: `src/mcp_server/tools.py` - Tool definitions
- **New**: `start_new_mcp_server.ps1` - PowerShell startup script
- **New**: `start_new_mcp_server.bat` - Batch startup script
- **New**: `test_mcp_client.py` - Test client
- **New**: `test_draft_email.py` - Draft email test
- **New**: `test_list_meetings.py` - List meetings test
- **New**: `test_summarize_emails.py` - Summarize emails test
- **New**: `test_send_email.py` - Send email test
- **New**: `test_get_email_details.py` - Get email details test
- **New**: `test_search_emails.py` - Search emails test
- **New**: `test_mark_emails_read.py` - Mark emails read test
- **New**: `MCP_IMPLEMENTATION.md` - This documentation

## Current MCP Tool Status

✅ **Implemented Tools (8/8) - COMPLETE!**:
1. `schedule_meeting` - Schedule meetings with natural language
2. `draft_email_response` - Draft email responses with multiple types
3. `list_upcoming_meetings` - List calendar events with details
4. `summarize_unread_emails` - Summarize unread emails with categorization
5. `send_email` - Send emails with multiple recipients and HTML support
6. `get_email_details` - Get detailed information about specific emails
7. `search_emails` - Search emails with Gmail query syntax
8. `mark_emails_read` - Mark specific emails as read

🎉 **ALL TOOLS IMPLEMENTED!** 🎉
