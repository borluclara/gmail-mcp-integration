# Gmail MCP Integration Testing Guide

## Prerequisites

1. **Google Cloud Setup**:
   - Enable Gmail API and Google Calendar API in Google Cloud Console
   - Create OAuth 2.0 credentials (Web application)
   - Add `http://localhost:8000/auth/callback` to authorized redirect URIs

2. **Environment Configuration**:
   - Create `.env` file in project root with Google OAuth credentials
   - Virtual environment is already set up at `myenv/`

## Testing Steps

### Step 1: Setup Environment Variables

Create `.env` file in project root:
```
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback
```

### Step 2: Test Demo Frontend

1. **Start the demo frontend**:
   ```powershell
   cd c:\Users\ClaraBorlu\Desktop\gmail-mcp-integration\src\demo_frontend
   C:/Users/ClaraBorlu/Desktop/gmail-mcp-integration/myenv/Scripts/python.exe main.py
   ```

2. **Access the application**:
   - Open browser: `http://localhost:8000`
   - Click "Login with Google"
   - Complete OAuth flow
   - You should see the dashboard with Gmail and Calendar sections

3. **Test Gmail Features**:
   - Click "View Emails" to see your emails
   - Click "Summarize Unread" to test email summarization
   - Click on any email to see draft response functionality

4. **Test Calendar Features**:
   - Click "View Calendar" to see your calendar events
   - Test creating events through the interface

### Step 3: Test MCP Server

1. **Start MCP server** (in new terminal):
   ```powershell
   cd c:\Users\ClaraBorlu\Desktop\gmail-mcp-integration\src\mcp_server
   C:/Users/ClaraBorlu/Desktop/gmail-mcp-integration/myenv/Scripts/python.exe main.py
   ```

2. **Test MCP Tools via Demo Frontend**:
   - Go to `http://localhost:8000/mcp-demo`
   - Test each of the 8 available tools:
     - `schedule_meeting`: "Schedule meeting with john@example.com at 2pm tomorrow"
     - `summarize_unread_emails`: "Summarize my unread emails"
     - `draft_email_response`: Test with specific email ID
     - `get_recent_emails`: Get recent emails
     - `search_emails`: Search for specific emails
     - `send_email`: Send a test email
     - `get_calendar_events`: Get calendar events
     - `create_calendar_event`: Create calendar event

### Step 4: Test Natural Language Features

1. **Meeting Scheduling**:
   - Input: "I want to schedule meeting with test@example.com at 2pm"
   - Expected: Creates calendar event and sends invite

2. **Email Summarization**:
   - Click "Summarize Unread" button
   - Expected: AI-generated summary of unread emails

3. **Response Drafting**:
   - Click on any email in the list
   - Expected: AI-generated draft response

## Expected Behaviors

### Demo Frontend (Port 8000)
- ✅ OAuth login/logout
- ✅ Dashboard with Gmail/Calendar sections
- ✅ Email list with search functionality
- ✅ Calendar events display
- ✅ MCP tool testing interface

### MCP Server (Stdio)
- ✅ 8 MCP tools available
- ✅ Natural language processing
- ✅ Gmail API integration
- ✅ Calendar API integration
- ✅ AI response generation

## Troubleshooting

### Common Issues:

1. **"No module named 'google'"**:
   - Solution: Already installed in virtual environment

2. **"Credentials not found"**:
   - Solution: Check `.env` file and Google Cloud setup

3. **"Access denied"**:
   - Solution: Verify redirect URIs in Google Cloud Console

4. **"Invalid token"**:
   - Solution: Re-authenticate through OAuth flow

### File Structure Verification:
```
src/
├── mcp_server/
│   ├── mcp_server.py (MCP server)
│   ├── mcp_protocol.py (JSON-RPC protocol)
│   └── tools.py (MCP tools)
├── demo_frontend/
│   ├── main.py (FastAPI app)
│   └── templates/ (HTML templates)
├── services/
│   ├── auth_service.py
│   ├── gmail_services.py
│   └── calendar_service.py
└── utils/
    ├── config.py
    └── helpers.py
tests/
├── mcp_tools/              # Individual tool tests
│   ├── test_summarize_emails.py
│   ├── test_send_email.py
│   ├── test_search_emails.py
│   ├── test_mark_emails_read.py
│   ├── test_list_meetings.py
│   ├── test_get_email_details.py
│   └── test_draft_email.py
├── integration/            # Integration tests
│   ├── test_mcp_client.py
│   └── test_voice.py
└── run_tests.py           # Test runner
```

## Integration Testing

1. **Full Flow Test**:
   - Start demo frontend
   - Complete OAuth
   - Test all three main features:
     - Schedule meeting via natural language
     - Summarize unread emails
     - Draft email responses

2. **MCP Integration Test**:
   - Use MCP demo page to test all 8 tools
   - Verify natural language understanding
   - Check API responses

## Next Steps

After successful testing:
1. Deploy to production environment
2. Configure production OAuth credentials
3. Set up monitoring and logging
4. Add error handling improvements
5. Scale for multiple users

## Support

If you encounter issues:
1. Check console logs in browser
2. Check terminal output for errors
3. Verify Google Cloud API quotas
4. Ensure all dependencies are installed
