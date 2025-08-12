# Gmail MCP Integration

A complete implementation of Gmail and Google Calendar integration using the Model Context Protocol (MCP) for AI assistants.

## Features

### 🗓️ Smart Meeting Scheduling
- **Natural Language Processing**: Schedule meetings using plain English
- **Examples**: 
  - "Schedule meeting with john@example.com at 2pm tomorrow about project review"
  - "Meeting with team@company.com on Friday at 10am for 2 hours about budget planning"
- **Automatic Parsing**: Extracts participants, time, date, duration, and subject
- **Calendar Integration**: Creates Google Calendar events with Meet links

### 📧 Email Summarization
- **Intelligent Summaries**: AI-powered analysis of unread emails
- **Categorization**: Groups emails by sender, urgency, and meeting requests
- **Priority Detection**: Highlights urgent and important emails
- **Batch Processing**: Handles multiple emails efficiently

### ✍️ AI Response Drafting
- **Context-Aware Responses**: Generates appropriate replies based on email content
- **Multiple Response Types**:
  - Accept: Positive responses to requests/invitations
  - Decline: Polite refusal responses
  - Question: Inquiry-based responses
  - Acknowledge: Confirmation responses
  - Custom: User-defined response instructions

## Architecture

```
gmail-mcp-integration/
├── src/
│   ├── mcp_server/           # MCP server implementation
│   │   ├── mcp_server.py    # Main MCP server with proper protocol support
│   │   ├── mcp_protocol.py  # JSON-RPC 2.0 protocol implementation
│   │   └── tools.py         # MCP tool definitions
│   ├── services/            # Core services
│   │   ├── auth_service.py  # Google OAuth 2.0 authentication
│   │   ├── gmail_services.py # Gmail API operations
│   │   └── calendar_service.py # Google Calendar operations
│   ├── utils/               # Utility functions
│   │   ├── config.py        # Configuration management
│   │   └── helpers.py       # Helper functions for parsing and AI
│   └── demo_frontend/       # Web demo interface
│       ├── main.py          # FastAPI application
│       ├── templates/       # HTML templates
│       └── static/          # CSS and assets
├── tests/                   # Organized test suite
│   ├── mcp_tools/          # Individual MCP tool tests
│   ├── integration/        # Integration and protocol tests
│   └── run_tests.py        # Test runner script
├── config/                  # Configuration files
├── requirements.txt         # Python dependencies
├── .env                    # Environment variables
├── run_tests.bat           # Test execution script
└── setup.py                # Setup script
```

## Prerequisites

1. **Python 3.8+** installed
2. **Google Cloud Project** with Gmail and Calendar APIs enabled
3. **OAuth 2.0 credentials** from Google Cloud Console

## Setup Instructions

### 1. Google Cloud Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the following APIs:
   - Gmail API
   - Google Calendar API
   - Google+ API (for user info)

4. Create OAuth 2.0 credentials:
   - Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
   - Application type: Web application
   - Authorized redirect URIs: `http://localhost:8000/auth/callback`
   - Note down the Client ID and Client Secret

### 2. Environment Configuration

Create your configuration files from the provided examples:

```bash
# Copy environment variables template
cp .env.example .env

# Copy credentials template  
cp config/credentials.json.example config/credentials.json
```

Update the `.env` file with your credentials:

```env
# Google OAuth 2.0 Credentials
GOOGLE_CLIENT_ID=your_client_id_here
GOOGLE_CLIENT_SECRET=your_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback

# MCP Server Configuration
MCP_SERVER_HOST=localhost
MCP_SERVER_PORT=8080

# Demo Frontend Configuration
DEMO_HOST=localhost
DEMO_PORT=8000
APP_NAME=Gmail MCP Integration
DEBUG=True
LOG_LEVEL=INFO

# Optional: Anthropic API for enhanced AI features
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

Update `config/credentials.json` with your Google OAuth credentials from the Google Cloud Console.

### 3. Installation

#### Option A: Automated Setup (Recommended)

```bash
# Windows
run_demo.bat

# This will:
# 1. Create virtual environment
# 2. Install dependencies
# 3. Start demo frontend
```

#### Option B: Manual Setup

```bash
# Create virtual environment
python -m venv myenv

# Activate virtual environment
# Windows:
myenv\Scripts\activate
# macOS/Linux:
source myenv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run setup script
python setup.py
```

## Usage

### 1. Start Demo Frontend

```bash
# Windows
run_demo.bat

# Or manually:
cd src/demo_frontend
python main.py
```

Open your browser to `http://localhost:8000`

### 2. Authenticate with Google

1. Click "Login with Google"
2. Complete OAuth flow
3. Grant permissions for Gmail and Calendar access

### 3. Use the Features

#### Web Interface
- **Dashboard**: Overview of emails and meetings
- **Emails**: Manage and summarize emails
- **Calendar**: Schedule and view meetings
- **MCP Demo**: Test MCP tools directly

#### Natural Language Examples

**Meeting Scheduling:**
```
"Schedule meeting with alice@company.com at 2pm tomorrow about quarterly review"
"Meeting with bob@example.com on Friday at 10am for 1.5 hours about project planning"
"Call with team@startup.com next Monday at 3pm to discuss budget"
```

**Email Responses:**
- Accept: "Thank you for your invitation. I would be happy to attend."
- Decline: "Unfortunately, I won't be able to make it due to a scheduling conflict."
- Question: "Could you provide more details about the agenda?"

### 4. Start MCP Server

```bash
# Windows - Recommended (Proper MCP Protocol)
.\start_new_mcp_server.bat

# Or using PowerShell
.\start_new_mcp_server.ps1

# Or manually:
cd src/mcp_server
python mcp_server.py
```

The MCP server will be available for AI assistant integration via stdio protocol.

## MCP Integration

### Starting the MCP Server

**Important**: Ensure user authentication is completed via the demo frontend before starting the MCP server.

#### Option A: Automated Startup (Recommended)
```bash
# Windows Batch Script
.\start_new_mcp_server.bat

# PowerShell Script  
.\start_new_mcp_server.ps1
```

#### Option B: Manual Startup
```bash
# Activate virtual environment
myenv\Scripts\activate

# Set Python path
set PYTHONPATH=%CD%\src;%PYTHONPATH%

# Start MCP server
python src\mcp_server\mcp_server.py
```

### Server Configuration
- **Host**: localhost
- **Port**: 8080  
- **Protocol**: stdio (Standard Input/Output)
- **Transport**: JSON-RPC 2.0
- **Implementation**: Proper MCP protocol compliance

### Available Tools

| Tool Name | Description | Parameters |
|-----------|-------------|------------|
| `schedule_meeting` | Schedule meetings with natural language | `request` (string) |
| `hybrid_voice_schedule_meeting` | Schedule meetings using voice + emails | `emails` (array), `voice_text` (string) |
| `summarize_unread_emails` | Get intelligent email summaries | `max_emails` (int) |
| `draft_email_response` | Generate email responses | `email_id`, `response_type`, `custom_instruction` |
| `get_email_details` | Retrieve specific email information | `email_id` |
| `send_email` | Send emails programmatically | `to`, `subject`, `body`, `thread_id` |
| `list_upcoming_meetings` | Get calendar events | `max_results` |
| `search_emails` | Search emails with queries | `query`, `max_results` |
| `mark_emails_read` | Mark emails as read | `email_ids` |

### Integration with AI Assistants

1. **Ensure Authentication**: User must be authenticated via demo frontend
2. **Start MCP Server**: Use `.\start_new_mcp_server.bat` or `python src/mcp_server/mcp_server.py`
3. **Configure AI Assistant**: Point to `localhost:8080` with stdio transport
4. **Use Tools**: AI can now access Gmail and Calendar through MCP

### Example MCP Tool Usage

```python
# Initialize MCP connection
await mcp_client.initialize()

# Schedule a meeting
await mcp_client.call_tool("schedule_meeting", {
    "request": "Schedule meeting with john@example.com tomorrow at 2pm about project review"
})

# Summarize emails
await mcp_client.call_tool("summarize_unread_emails", {
    "max_emails": 20,
    "include_spam": False
})

# Draft response
await mcp_client.call_tool("draft_email_response", {
    "email_id": "email_123",
    "response_type": "accept",
    "custom_instruction": ""
})
```

## Testing

### Automated Test Suite

Run the organized test suite using the batch script:

```bash
# Run all tests
run_tests.bat all

# Run only MCP tools tests
run_tests.bat tools

# Run only integration tests
run_tests.bat integration
```

**Test Structure:**
```
tests/
├── mcp_tools/           # Individual MCP tool tests
│   ├── test_summarize_emails.py
│   ├── test_send_email.py
│   ├── test_search_emails.py
│   ├── test_mark_emails_read.py
│   ├── test_list_meetings.py
│   ├── test_get_email_details.py
│   └── test_draft_email.py
├── integration/         # Integration and protocol tests
│   ├── test_mcp_client.py
│   └── test_voice.py
└── run_tests.py        # Test runner script
```

### Manual Testing

#### Test the Demo Frontend

1. Navigate to `http://localhost:8000`
2. Complete Google authentication
3. Test each feature:
   - Schedule meetings using natural language
   - Summarize emails
   - Draft responses to emails
   - View calendar events

#### Test MCP Server

1. **Start the MCP server**: `.\start_new_mcp_server.bat`
2. Use the MCP Demo page at `http://localhost:8000/mcp-demo`
3. Test each of the 8 available tools:
   - `schedule_meeting`
   - `summarize_unread_emails` 
   - `draft_email_response`
   - `get_email_details`
   - `send_email`
   - `list_upcoming_meetings`
   - `search_emails`
   - `mark_emails_read`
4. Verify outputs match expected behavior

### Test Integration

1. Start demo frontend: `run_demo.bat`
2. Authenticate via frontend
3. Start MCP server: `.\start_new_mcp_server.bat`
4. Use MCP tools through the demo interface
5. Verify actions are reflected in Gmail/Calendar

## Troubleshooting

### Common Issues

1. **Authentication Errors**
   - Check Google Cloud Console credentials
   - Ensure redirect URI matches exactly
   - Verify APIs are enabled

2. **Import Errors**
   - Check Python path configuration
   - Ensure virtual environment is activated
   - Install missing dependencies

3. **Permission Denied**
   - Re-authenticate with Google
   - Check OAuth scopes in configuration
   - Verify API quotas in Google Cloud Console

4. **MCP Server Issues**
   - Ensure user is authenticated first via demo frontend
   - Use `.\start_new_mcp_server.bat` for proper protocol implementation
   - Check server logs for errors
   - Verify stdio communication is working
   - Ensure Python path includes src directory

### Debug Mode

Enable debug mode by setting `DEBUG=True` in `.env`:

```env
DEBUG=True
LOG_LEVEL=DEBUG
```

This will provide detailed logging for troubleshooting.

### Logs

Check application logs:
- Demo frontend: Console output
- MCP server: Console output
- Browser: Developer tools console

## Security Considerations

1. **OAuth 2.0**: Uses secure Google OAuth 2.0 flow
2. **Token Storage**: Tokens stored locally in `config/token.json`
3. **Environment Variables**: Sensitive data in `.env` file
4. **HTTPS**: Use HTTPS in production
5. **API Quotas**: Monitor Google API usage

## Development

### Project Structure

- `src/mcp_server/`: MCP server implementation
- `src/services/`: Core API services
- `src/utils/`: Utility functions
- `src/demo_frontend/`: Web interface
- `config/`: Configuration files
- `requirements.txt`: Dependencies

### Adding New Features

1. **New MCP Tool**: Add to `src/mcp_server/tools.py`
2. **New Service**: Create in `src/services/`
3. **New Helper**: Add to `src/utils/helpers.py`
4. **New UI**: Update templates in `src/demo_frontend/templates/`

### Testing

```bash
# Run setup
python setup.py

# Test individual components
python -m pytest tests/  # If you add tests

# Manual testing through demo interface
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review Google Cloud Console setup
3. Verify environment configuration
4. Check application logs for errors

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes
4. Test thoroughly
5. Submit a pull request

## Changelog

### v1.0.0
- Initial release
- Complete MCP integration
- Gmail and Calendar support
- Natural language processing
- Web demo interface
- Comprehensive documentation
