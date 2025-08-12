"""
Demo Frontend for Gmail MCP Integration.

This FastAPI application provides a web interface for:
1. Google OAuth authentication
2. Testing MCP server functionality
3. Demonstrating Gmail and Calendar integration features
"""

import asyncio
import json
import os
import sys
import urllib.parse
from typing import Dict, List, Optional
from fastapi import FastAPI, Request, HTTPException, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
import uvicorn
import logging

# Allow insecure transport for development (localhost)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from services.auth_service import AuthService
from services.gmail_services import GmailService
from services.calendar_service import CalendarService
from utils.config import get_app_config, load_config
from utils.helpers import (
    generate_email_summary, 
    draft_email_response, 
    parse_meeting_request
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load configuration
config = load_config()
app_config = get_app_config()

# Initialize FastAPI app
app = FastAPI(
    title="Gmail MCP Integration Demo",
    description="Demo application for Gmail MCP integration with scheduling, email summary, and response drafting features",
    version="1.0.0"
)

# Add session middleware
app.add_middleware(SessionMiddleware, secret_key="your-secret-key-here")

# Setup templates and static files
template_dir = os.path.join(os.path.dirname(__file__), "templates")
static_dir = os.path.join(os.path.dirname(__file__), "static")
templates = Jinja2Templates(directory=template_dir)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Global services
auth_service = AuthService()
gmail_service = None
calendar_service = None

def get_authenticated_services(request: Request):
    """Get authenticated services from session."""
    if not request.session.get('authenticated'):
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    credentials = auth_service.get_credentials()
    if not credentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    return {
        'gmail': GmailService(credentials),
        'calendar': CalendarService(credentials)
    }

@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    """Landing page."""
    authenticated = request.session.get('authenticated', False)
    
    return templates.TemplateResponse("landing.html", {
        "request": request,
        "authenticated": authenticated
    })

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Dashboard page."""
    authenticated = request.session.get('authenticated', False)
    user_info = request.session.get('user_info', {})
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "authenticated": authenticated,
        "user_info": user_info,
        "app_name": app_config['app_name']
    })

@app.get("/auth/login")
async def login(request: Request):
    """Initiate Google OAuth login."""
    try:
        authorization_url, flow = auth_service.initiate_oauth_flow(
            redirect_uri=config['GOOGLE_REDIRECT_URI']
        )
        
        # Store flow in session (in production, use a more secure method)
        request.session['oauth_flow'] = json.dumps({
            '_client_config': {
                'web': {
                    'client_id': config['GOOGLE_CLIENT_ID'],
                    'client_secret': config['GOOGLE_CLIENT_SECRET'],
                    'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                    'token_uri': 'https://oauth2.googleapis.com/token',
                    'redirect_uris': [config['GOOGLE_REDIRECT_URI']]
                }
            }
        })
        
        return RedirectResponse(url=authorization_url)
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")

@app.get("/auth/callback")
async def auth_callback(request: Request):
    """Handle OAuth callback."""
    try:
        # Get authorization code from callback
        authorization_response = str(request.url)
        
        # Restore flow from session
        flow_json = request.session.get('oauth_flow')
        if not flow_json:
            raise HTTPException(status_code=400, detail="OAuth flow not found")
        
        from google_auth_oauthlib.flow import Flow
        import json
        
        # Parse the stored flow data
        flow_data = json.loads(flow_json)
        
        flow = Flow.from_client_config(
            flow_data['_client_config'],
            scopes=auth_service.scopes
        )
        flow.redirect_uri = config['GOOGLE_REDIRECT_URI']
        
        # Complete OAuth flow
        credentials = auth_service.complete_oauth_flow(flow, authorization_response)
        
        # Get user info
        user_info = auth_service.get_user_info()
        
        # Store in session
        request.session['authenticated'] = True
        request.session['user_info'] = user_info
        
        # Clean up
        request.session.pop('oauth_flow', None)
        
        return RedirectResponse(url="/dashboard")
        
    except Exception as e:
        logger.error(f"Callback error: {e}")
        raise HTTPException(status_code=500, detail="Authentication callback failed")

@app.get("/auth/logout")
async def logout(request: Request):
    """Logout user."""
    request.session.clear()
    auth_service.revoke_credentials()
    return RedirectResponse(url="/")

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Main dashboard."""
    try:
        user_info = request.session.get('user_info', {})
        
        # Get recent emails and meetings
        unread_emails = services['gmail'].list_unread_emails(max_results=5)
        upcoming_meetings = services['calendar'].list_upcoming_meetings(max_results=5)
        
        return templates.TemplateResponse("dashboard.html", {
            "request": request,
            "user_info": user_info,
            "unread_emails": unread_emails,
            "upcoming_meetings": upcoming_meetings,
            "app_name": app_config['app_name']
        })
        
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load dashboard")

@app.get("/emails", response_class=HTMLResponse)
async def emails(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Email management page."""
    try:
        unread_emails = services['gmail'].list_unread_emails(max_results=20)
        
        return templates.TemplateResponse("emails.html", {
            "request": request,
            "emails": unread_emails,
            "app_name": app_config['app_name']
        })
        
    except Exception as e:
        logger.error(f"Emails error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load emails")

@app.post("/emails/summarize")
async def summarize_emails(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Summarize unread emails."""
    try:
        unread_emails = services['gmail'].list_unread_emails(max_results=20)
        summary = generate_email_summary(unread_emails)
        
        return {"summary": summary}
        
    except Exception as e:
        logger.error(f"Email summary error: {e}")
        raise HTTPException(status_code=500, detail="Failed to summarize emails")

@app.post("/emails/{email_id}/draft-response")
async def draft_response(
    email_id: str,
    response_type: str = Form(...),
    custom_instruction: str = Form(""),
    services: Dict = Depends(get_authenticated_services)
):
    """Draft a response to an email."""
    try:
        email = services['gmail'].get_email_by_id(email_id)
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        
        response = draft_email_response(email, response_type, custom_instruction)
        
        return response
        
    except Exception as e:
        logger.error(f"Draft response error: {e}")
        raise HTTPException(status_code=500, detail="Failed to draft response")

@app.get("/calendar", response_class=HTMLResponse)
async def calendar(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Calendar management page - redirect to new calendar."""
    # Redirect to the new calendar page to avoid confusion
    return RedirectResponse(url="/calendar/new", status_code=302)

@app.get("/calendar/new", response_class=HTMLResponse)
async def calendar_new(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Enhanced calendar management page with new UI."""
    logger.info("Loading calendar page...")
    
    try:
        # Ensure credentials are refreshed
        credentials = auth_service.get_credentials()
        if hasattr(credentials, 'expired') and credentials.expired:
            from google.auth.transport.requests import Request
            logger.info("Credentials expired, refreshing...")
            credentials.refresh(Request())
            logger.info("Successfully refreshed credentials")
    except Exception as refresh_error:
        logger.error(f"Error refreshing credentials: {refresh_error}")
        if "invalid_grant" in str(refresh_error).lower() or "expired" in str(refresh_error).lower():
            logger.warning("Credentials can't be refreshed, redirecting to login")
            return RedirectResponse(url="/auth/login", status_code=302)
    
    try:
        # Get the calendar service - ensure it's the same instance used for scheduling
        calendar_service = services['calendar']
        logger.info("Got calendar service instance")
        
        # Get upcoming meetings with more results and better error handling
        try:
            logger.info("About to call list_upcoming_meetings from frontend")
            upcoming_meetings = calendar_service.list_upcoming_meetings(max_results=50)
            logger.info(f"Retrieved {len(upcoming_meetings)} upcoming meetings")
            
            # Log meeting details for debugging
            for i, meeting in enumerate(upcoming_meetings[:3]):  # Log first 3 meetings
                logger.info(f"Meeting {i+1}: {meeting.get('title', 'No title')} at {meeting.get('start', 'No time')}")
            
            # Debug - print raw meetings if we have any to help diagnose formatting issues
            if upcoming_meetings:
                logger.info(f"First meeting raw data: {upcoming_meetings[0]}")
                
        except Exception as calendar_error:
            logger.error(f"Error retrieving calendar events: {calendar_error}")
            upcoming_meetings = []
            
            # Check for auth errors
            if "unauthorized" in str(calendar_error).lower() or "unauthenticated" in str(calendar_error).lower():
                logger.warning("Authentication error when accessing calendar, redirecting to login")
                return RedirectResponse(url="/auth/login", status_code=302)
        
        # Clear any cached error messages
        if "calendar_error" in request.session:
            del request.session["calendar_error"]
        
        # Return the calendar template
        return templates.TemplateResponse("calendar_new.html", {
            "request": request,
            "meetings": upcoming_meetings,
            "authenticated": True,
            "app_name": app_config['app_name']
        })
        
    except Exception as e:
        logger.error(f"Calendar page error: {str(e)}")
        error_message = urllib.parse.quote("Unable to load calendar data. Please try refreshing the page or logging in again.")
        return RedirectResponse(url=f"/dashboard?error={error_message}", status_code=302)

@app.post("/calendar/schedule")
async def schedule_meeting(
    meeting_request: str = Form(...),
    services: Dict = Depends(get_authenticated_services)
):
    """Schedule a meeting from natural language request."""
    try:
        logger.info(f"Received meeting request: {meeting_request}")
        
        # Parse the meeting request
        parsed_request = parse_meeting_request(meeting_request)
        
        if not parsed_request:
            logger.warning("Failed to parse meeting request")
            raise HTTPException(status_code=400, detail="Could not parse meeting request. Please ensure your request includes email addresses and a clear date/time.")
        
        logger.info(f"Parsed meeting details: {parsed_request}")
        
        # Ensure we have required fields
        if not parsed_request.get("participants"):
            raise HTTPException(status_code=400, detail="No participants found in the request. Please include email addresses.")
        
        # Ensure start_datetime is present and properly formatted
        if "start_datetime" not in parsed_request or not parsed_request["start_datetime"]:
            from datetime import datetime, timedelta
            import pytz
            logger.warning("No start_datetime in parsed request, using default")
            # Default to 1 hour from now
            default_time = datetime.now(pytz.UTC) + timedelta(hours=1)
            parsed_request["start_datetime"] = default_time.isoformat()
        
        # Get the same calendar service instance
        calendar_service = services['calendar']
        
        # Schedule the meeting with detailed logging
        logger.info("Calling calendar service to schedule meeting...")
        logger.info(f"Title: {parsed_request['title']}")
        logger.info(f"Participants: {parsed_request['participants']}")
        logger.info(f"Start time: {parsed_request['start_datetime']}")
        logger.info(f"Duration: {parsed_request.get('duration', 60)} minutes")
        
        meeting = calendar_service.schedule_meeting(
            title=parsed_request["title"],
            participants=parsed_request["participants"],
            start_datetime=parsed_request["start_datetime"],
            duration=parsed_request.get("duration", 60),
            description=parsed_request.get("description", ""),
            location=parsed_request.get("location", "")
        )
        
        # Log successful meeting creation with ID
        meeting_id = meeting.get('id', 'unknown')
        logger.info(f"Meeting created successfully with ID: {meeting_id}")
        
        # Add a small delay to ensure the meeting is indexed by Google Calendar
        import asyncio
        await asyncio.sleep(1)
        
        # Try to verify the meeting was created by fetching it
        try:
            verification = calendar_service.get_meeting_by_id(meeting_id)
            if verification:
                logger.info(f"Meeting verification successful: {verification.get('title', 'No title')}")
            else:
                logger.warning(f"Meeting created but verification failed for ID: {meeting_id}")
        except Exception as verify_error:
            logger.warning(f"Could not verify meeting creation: {verify_error}")
        
        return meeting
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except ValueError as ve:
        logger.error(f"Value error in scheduling: {ve}")
        raise HTTPException(status_code=400, detail=f"Invalid meeting details: {str(ve)}")
    except Exception as e:
        logger.error(f"Schedule meeting error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to schedule meeting: {str(e)}")




@app.get("/api/calendar/debug")
async def debug_calendar(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Debug calendar service to check what meetings are being returned."""
    try:
        calendar_service = services['calendar']
        
        # Get various meeting queries to debug
        debug_info = {
            "service_info": str(type(calendar_service)),
            "credentials_valid": bool(auth_service.get_credentials()),
        }
        
        try:
            # Try different time ranges and limits
            all_meetings = calendar_service.list_upcoming_meetings(max_results=100)
            recent_meetings = calendar_service.list_upcoming_meetings(max_results=10)
            
            debug_info.update({
                "all_meetings_count": len(all_meetings),
                "recent_meetings_count": len(recent_meetings),
                "all_meetings": [
                    {
                        "id": meeting.get("id", "no-id"),
                        "title": meeting.get("title", "No title"),
                        "start": meeting.get("start", "No start time"),
                        "end": meeting.get("end", "No end time"),
                        "created": meeting.get("created", "No created time"),
                        "updated": meeting.get("updated", "No updated time"),
                    }
                    for meeting in all_meetings[:20]  # Show first 20 meetings
                ],
                "recent_meetings": [
                    {
                        "id": meeting.get("id", "no-id"),
                        "title": meeting.get("title", "No title"),
                        "start": meeting.get("start", "No start time"),
                        "end": meeting.get("end", "No end time"),
                    }
                    for meeting in recent_meetings
                ]
            })
            
        except Exception as calendar_error:
            debug_info["calendar_error"] = str(calendar_error)
            debug_info["calendar_error_type"] = str(type(calendar_error))
        
        return debug_info
        
    except Exception as e:
        logger.error(f"Debug calendar error: {e}")
        return {
            "error": str(e),
            "error_type": str(type(e))
        }

@app.post("/api/calendar/force-refresh")
async def force_refresh_calendar(request: Request, services: Dict = Depends(get_authenticated_services)):
    """Force refresh calendar data by clearing any caches."""
    try:
        logger.info("Force refreshing calendar data")
        
        # Force credential refresh
        credentials = auth_service.get_credentials()
        if credentials:
            from google.auth.transport.requests import Request
            logger.info("Refreshing credentials")
            try:
                credentials.refresh(Request())
                logger.info("Credentials refreshed successfully")
            except Exception as refresh_error:
                logger.error(f"Error refreshing credentials: {refresh_error}")
                # Continue anyway, the service will handle this
        
        # Get fresh calendar service instance
        logger.info("Creating new calendar service instance")
        calendar_service = CalendarService(credentials)
        
        # Test the connection by making a simple API call
        try:
            logger.info("Testing calendar connection")
            test_events = calendar_service.list_upcoming_meetings(max_results=1)
            logger.info(f"Connection test successful. Found {len(test_events)} events.")
        except Exception as test_error:
            logger.error(f"Error testing calendar connection: {test_error}")
            return {"success": False, "error": f"Calendar connection failed: {str(test_error)}"}
        
        # Get fresh meetings
        meetings = calendar_service.list_upcoming_meetings(max_results=50)
        
        return {
            "success": True,
            "meetings_count": len(meetings),
            "meetings": [
                {
                    "id": meeting.get("id"),
                    "title": meeting.get("title"),
                    "start": meeting.get("start"),
                    "end": meeting.get("end")
                }
                for meeting in meetings[:10]  # Return first 10
            ]
        }
    except Exception as e:
        logger.error(f"Force refresh error: {e}")
        return {
            "success": False,
            "error": str(e)
        }
@app.get("/mcp-demo", response_class=HTMLResponse)
async def mcp_demo(request: Request):
    """MCP integration demo page."""
    authenticated = request.session.get('authenticated', False)
    
    return templates.TemplateResponse("mcp_demo.html", {
        "request": request,
        "authenticated": authenticated,
        "app_name": app_config['app_name']
    })
    
@app.post("/api/mcp/call-tool")
async def call_mcp_tool(request: Request):
    """Proxy endpoint to call MCP server tools."""
    try:
        data = await request.json()
        tool_name = data.get("tool_name")
        arguments = data.get("arguments", {})
        
        if not tool_name:
            return {"success": False, "error": "Tool name is required"}
        
        # Import the MCP server and initialize it properly
        from mcp_server.mcp_server import GmailMCPServer
        import sys
        import os
        
        # Add path for imports
        sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
        
        # Initialize services (similar to what main() does in mcp_server)
        from services.auth_service import AuthService
        from services.gmail_services import GmailService
        from services.calendar_service import CalendarService
        from utils.config import load_config
        
        # Load config
        config = load_config()
        
        # Initialize services
        auth_service = AuthService(
            credentials_path="config/credentials.json", 
            token_path="config/token.json"
        )
        
        if not auth_service.is_authenticated():
            return {"success": False, "error": "Not authenticated! Please ensure you're logged in."}
        
        gmail_service = GmailService(auth_service.get_credentials())
        calendar_service = CalendarService(auth_service.get_credentials())
        
        # Create server instance and initialize it with services
        mcp_server = GmailMCPServer()
        mcp_server.auth_service = auth_service
        mcp_server.gmail_service = gmail_service
        mcp_server.calendar_service = calendar_service
        mcp_server.config = config
        
        # Call the specific tool handler method directly
        if tool_name == "hybrid_voice_schedule_meeting":
            result = await mcp_server._handle_hybrid_voice_schedule_meeting(arguments)
        elif tool_name == "schedule_meeting":
            result = await mcp_server._handle_schedule_meeting(arguments)
        elif tool_name == "summarize_unread_emails":
            result = await mcp_server._handle_summarize_unread_emails(arguments)
        elif tool_name == "draft_email_response":
            result = await mcp_server._handle_draft_email_response(arguments)
        elif tool_name == "get_email_details":
            result = await mcp_server._handle_get_email_details(arguments)
        elif tool_name == "send_email":
            result = await mcp_server._handle_send_email(arguments)
        elif tool_name == "list_upcoming_meetings":
            result = await mcp_server._handle_list_upcoming_meetings(arguments)
        elif tool_name == "search_emails":
            result = await mcp_server._handle_search_emails(arguments)
        elif tool_name == "mark_emails_read":
            result = await mcp_server._handle_mark_emails_read(arguments)
        else:
            return {"success": False, "error": f"Unknown tool: {tool_name}"}
        
        # Extract the result content
        if result.content and len(result.content) > 0:
            return {
                "success": True,
                "result": result.content[0].text
            }
        else:
            return {
                "success": False,
                "error": "No content returned from MCP tool"
            }
        
    except Exception as e:
        logger.error(f"Error calling MCP tool {tool_name}: {e}")
        return {"success": False, "error": f"Error calling MCP tool: {str(e)}"}
    
@app.get("/hybrid-meeting", response_class=HTMLResponse)
async def hybrid_meeting_page(request: Request):
    """Hybrid meeting scheduler page (type emails + voice for details)."""
    authenticated = request.session.get('authenticated', False)
    user_info = request.session.get('user_info', {})
    
    if not authenticated:
        return RedirectResponse(url="/auth/login?next=/hybrid-meeting")
    
    return templates.TemplateResponse("hybrid_meeting.html", {
        "request": request,
        "authenticated": authenticated,
        "user_info": user_info,
        "app_name": app_config['app_name']
    })

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "gmail-mcp-demo"}

@app.get("/api/emails/{email_id}")
async def get_email_details(email_id: str, services: Dict = Depends(get_authenticated_services)):
    """Get email details API endpoint."""
    try:
        email = services['gmail'].get_email_by_id(email_id)
        if not email:
            raise HTTPException(status_code=404, detail="Email not found")
        return email
    except Exception as e:
        logger.error(f"Get email details error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get email details")

@app.post("/api/emails/send")
async def send_email_api(
    request: Request,
    services: Dict = Depends(get_authenticated_services)
):
    """Send email API endpoint."""
    try:
        body = await request.json()
        result = services['gmail'].send_email(
            to=body['to'],
            subject=body['subject'],
            body=body['body'],
            thread_id=body.get('thread_id')
        )
        return result
    except Exception as e:
        logger.error(f"Send email error: {e}")
        raise HTTPException(status_code=500, detail="Failed to send email")

@app.get("/api/calendar/meetings/{meeting_id}")
async def get_meeting_details(meeting_id: str, services: Dict = Depends(get_authenticated_services)):
    """Get meeting details API endpoint."""
    try:
        logger.info(f"Fetching meeting details for ID: {meeting_id}")
        meeting = services['calendar'].get_meeting_by_id(meeting_id)
        if not meeting:
            logger.warning(f"Meeting not found: {meeting_id}")
            raise HTTPException(status_code=404, detail="Meeting not found")
        logger.info(f"Successfully retrieved meeting: {meeting.get('id')}")
        return meeting
    except Exception as e:
        logger.error(f"Get meeting details error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get meeting details")

@app.delete("/api/calendar/meetings/{meeting_id}")
async def cancel_meeting(meeting_id: str, services: Dict = Depends(get_authenticated_services)):
    """Cancel a meeting API endpoint."""
    try:
        # Log the cancel request
        logger.info(f"Request to cancel meeting with ID: {meeting_id}")
        
        # First check if the meeting exists
        meeting = services['calendar'].get_meeting_by_id(meeting_id)
        if not meeting:
            logger.warning(f"Meeting not found with ID: {meeting_id}")
            raise HTTPException(status_code=404, detail="Meeting not found")
            
        # Then try to cancel it
        result = services['calendar'].cancel_meeting(meeting_id)
        if not result:
            logger.error(f"Failed to cancel meeting with ID: {meeting_id}")
            raise HTTPException(status_code=400, detail="Meeting could not be canceled")
        
        logger.info(f"Meeting canceled successfully: {meeting_id}")    
        return {"success": True, "message": "Meeting canceled successfully"}
    except HTTPException as he:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Cancel meeting error: {e}")
        raise HTTPException(status_code=500, detail="Failed to cancel meeting")

if __name__ == "__main__":
    logger.info(f"Starting {app_config['app_name']} demo on {app_config['host']}:{app_config['port']}")
    if app_config['debug']:
        uvicorn.run(
            "main:app",
            host=app_config['host'],
            port=app_config['port'],
            reload=True
        )
    else:
        uvicorn.run(
            app,
            host=app_config['host'],
            port=app_config['port']
        )
