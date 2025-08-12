"""
Gmail MCP Server - Model Context Protocol integration for Gmail and Calendar operations.

This server provides three main features:
1. Schedule meetings with natural language parsing
2. Summarize unread emails
3. Draft responses for emails
4. Voice-based meeting scheduling
"""

import asyncio
import logging
import os
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import json
import re

# Allow insecure transport for development (localhost)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import Resource, Tool, TextContent, ImageContent, EmbeddedResource, ReadResourceResult, ListResourcesResult, CallToolResult, ListToolsResult
from mcp.server.stdio import stdio_server
from mcp.server.session import ServerSession

# Import our services
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from services.auth_service import AuthService
from services.gmail_services import GmailService
from services.calendar_service import CalendarService
from utils.config import load_config
from utils.helpers import parse_meeting_request, generate_email_summary, draft_email_response
from mcp_server.tools import get_mcp_tools

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global services
auth_service = None
gmail_service = None
calendar_service = None
config = None

class GmailMCPServer:
    def __init__(self):
        self.server = Server("gmail-mcp-server")
        self.setup_server()
    
    def setup_server(self):
        """Setup MCP server with tools and resources."""
        
        # Tool definitions
        @self.server.list_tools()
        async def handle_list_tools() -> ListToolsResult:
            """List available tools."""
            return ListToolsResult(tools=get_mcp_tools())
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """Handle tool calls."""
            try:
                if name == "schedule_meeting":
                    return await self._schedule_meeting(arguments)
                elif name == "summarize_unread_emails":
                    return await self._summarize_unread_emails(arguments)
                elif name == "draft_email_response":
                    return await self._draft_email_response(arguments)
                elif name == "get_email_details":
                    return await self._get_email_details(arguments)
                elif name == "send_email":
                    return await self._send_email(arguments)
                elif name == "list_upcoming_meetings":
                    return await self._list_upcoming_meetings(arguments)
                elif name == "search_emails":
                    return await self._search_emails(arguments)
                elif name == "mark_emails_read":
                    return await self._mark_emails_read(arguments)
                elif name == "hybrid_voice_schedule_meeting":
                    return await self._hybrid_voice_schedule_meeting(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                logger.error(f"Error in tool {name}: {e}")
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=f"Error: {str(e)}"
                        )
                    ]
                )
    
    async def _schedule_meeting(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Schedule a meeting from natural language request."""
        global calendar_service
        
        request = arguments["request"]
        
        # Parse the meeting request
        parsed_request = parse_meeting_request(request)
        
        if not parsed_request:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text="Could not parse meeting request. Please provide details like participants, time, and subject."
                    )
                ]
            )
        
        try:
            # Schedule the meeting
            meeting = calendar_service.schedule_meeting(
                title=parsed_request["title"],
                participants=parsed_request["participants"],
                start_datetime=parsed_request["start_datetime"],
                duration=parsed_request.get("duration", 60),
                description=parsed_request.get("description", ""),
                location=parsed_request.get("location", "")
            )
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Meeting scheduled successfully!\n\n"
                             f"Title: {meeting['title']}\n"
                             f"Time: {meeting['start']} - {meeting['end']}\n"
                             f"Participants: {', '.join([a['email'] for a in meeting['attendees']])}\n"
                             f"Meeting Link: {meeting.get('meetingLink', 'N/A')}\n"
                             f"Event ID: {meeting['id']}"
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to schedule meeting: {str(e)}"
                    )
                ]
            )
    
    async def _summarize_unread_emails(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Summarize unread emails."""
        global gmail_service
        
        max_emails = arguments.get("max_emails", 20)
        
        try:
            # Get unread emails
            unread_emails = gmail_service.list_unread_emails(max_results=max_emails)
            
            if not unread_emails:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text="No unread emails found."
                        )
                    ]
                )
            
            # Generate summary
            summary = generate_email_summary(unread_emails)
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=summary
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to summarize emails: {str(e)}"
                    )
                ]
            )
    
    async def _draft_email_response(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Draft a response to an email."""
        global gmail_service
        
        email_id = arguments["email_id"]
        response_type = arguments["response_type"]
        custom_instruction = arguments.get("custom_instruction", "")
        
        try:
            # Get the original email
            email = gmail_service.get_email_by_id(email_id)
            
            if not email:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text="Email not found."
                        )
                    ]
                )
            
            # Draft the response
            response = draft_email_response(email, response_type, custom_instruction)
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Drafted response:\n\n"
                             f"To: {email['from']}\n"
                             f"Subject: {response['subject']}\n\n"
                             f"Body:\n{response['body']}\n\n"
                             f"Thread ID: {email['thread_id']}"
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to draft response: {str(e)}"
                    )
                ]
            )
    
    async def _get_email_details(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Get detailed information about an email."""
        global gmail_service
        
        email_id = arguments["email_id"]
        
        try:
            email = gmail_service.get_email_by_id(email_id)
            
            if not email:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text="Email not found."
                        )
                    ]
                )
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Email Details:\n\n"
                             f"From: {email['from']}\n"
                             f"To: {email['to']}\n"
                             f"Subject: {email['subject']}\n"
                             f"Date: {email['date']}\n"
                             f"Thread ID: {email['thread_id']}\n\n"
                             f"Body:\n{email['body']}"
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to get email details: {str(e)}"
                    )
                ]
            )
    
    async def _send_email(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Send an email."""
        global gmail_service
        
        to = arguments["to"]
        subject = arguments["subject"]
        body = arguments["body"]
        thread_id = arguments.get("thread_id")
        
        try:
            result = gmail_service.send_email(to, subject, body, thread_id)
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Email sent successfully! Message ID: {result['id']}"
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to send email: {str(e)}"
                    )
                ]
            )
    
    async def _list_upcoming_meetings(self, arguments: Dict[str, Any]) -> CallToolResult:
        """List upcoming meetings."""
        global calendar_service
        
        max_results = arguments.get("max_results", 10)
        
        try:
            meetings = calendar_service.list_upcoming_meetings(max_results=max_results)
            
            if not meetings:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text="No upcoming meetings found."
                        )
                    ]
                )
            
            meetings_text = "Upcoming Meetings:\n\n"
            for meeting in meetings:
                meetings_text += f"Title: {meeting['title']}\n"
                meetings_text += f"Time: {meeting['start']} - {meeting['end']}\n"
                meetings_text += f"Attendees: {', '.join([a['email'] for a in meeting['attendees']])}\n"
                meetings_text += f"Location: {meeting['location']}\n"
                meetings_text += f"Meeting Link: {meeting.get('meetingLink', 'N/A')}\n"
                meetings_text += "-" * 50 + "\n\n"
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=meetings_text
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to list meetings: {str(e)}"
                    )
                ]
            )
    
    async def _search_emails(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Search emails with query."""
        global gmail_service
        
        query = arguments["query"]
        max_results = arguments.get("max_results", 10)
        
        try:
            emails = gmail_service.search_emails(query, max_results=max_results)
            
            if not emails:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=f"No emails found matching query: {query}"
                        )
                    ]
                )
            
            emails_text = f"Found {len(emails)} emails matching '{query}':\n\n"
            for email in emails:
                emails_text += f"From: {email['from']}\n"
                emails_text += f"Subject: {email['subject']}\n"
                emails_text += f"Date: {email['date']}\n"
                emails_text += f"Snippet: {email['snippet']}\n"
                emails_text += f"ID: {email['id']}\n"
                emails_text += "-" * 50 + "\n\n"
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=emails_text
                    )
                ]
            )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to search emails: {str(e)}"
                    )
                ]
            )
    
    async def _mark_emails_read(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Mark emails as read."""
        global gmail_service
        
        email_ids = arguments["email_ids"]
        
        try:
            success = gmail_service.mark_as_read(email_ids)
            
            if success:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=f"Successfully marked {len(email_ids)} emails as read"
                        )
                    ]
                )
            else:
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text="Failed to mark emails as read"
                        )
                    ]
                )
        except Exception as e:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Failed to mark emails as read: {str(e)}"
                    )
                ]
            )
    
    async def _hybrid_voice_schedule_meeting(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Schedule a meeting using hybrid input: pre-filled emails with voice command."""
        try:
            logger.info(f"Hybrid voice scheduling called with arguments: {arguments}")
            
            emails = arguments.get("emails", [])
            voice_text = arguments.get("voice_text", "")
            
            logger.info(f"Emails: {emails}")
            logger.info(f"Voice text: '{voice_text}'")
            
            # Validate inputs
            if not emails:
                error_msg = "Error: No email addresses provided for hybrid voice scheduling"
                logger.error(error_msg)
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=error_msg
                        )
                    ]
                )
                
            if not voice_text:
                error_msg = "Error: No voice text provided. Please provide transcribed voice command."
                logger.error(error_msg)
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=error_msg
                        )
                    ]
                )
            
            logger.info("Parsing voice command for meeting details...")
            
            # Parse the voice command to extract meeting details using hybrid parsing
            from utils.helpers import parse_hybrid_meeting_request
            meeting_details = parse_hybrid_meeting_request(voice_text, emails)
            
            logger.info(f"Parsed meeting details: {meeting_details}")
            
            if not meeting_details:
                error_msg = f"Error: Could not parse meeting details from voice command.\n\nVoice Input: '{voice_text}'\n\nPlease try speaking more clearly with time, date, and meeting topic."
                logger.error(error_msg)
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=error_msg
                        )
                    ]
                )
            
            # Add the provided emails to the meeting details
            meeting_details["participants"] = emails
            logger.info(f"Meeting details with participants: {meeting_details}")
            
            # Schedule the meeting using calendar service
            try:
                logger.info("Initializing calendar service...")
                from services.auth_service import AuthService
                from services.calendar_service import CalendarService
                
                # Get authenticated credentials
                auth_service = AuthService()
                credentials = auth_service.get_credentials()
                
                if not credentials:
                    error_msg = "Error: No valid Google credentials found. Please authenticate first."
                    logger.error(error_msg)
                    return CallToolResult(
                        content=[
                            TextContent(
                                type="text",
                                text=error_msg
                            )
                        ]
                    )
                
                calendar_service = CalendarService(credentials)
                
                logger.info("Calling calendar service to schedule meeting...")
                meeting_result = calendar_service.schedule_meeting(
                    title=meeting_details['title'],
                    participants=meeting_details['participants'],
                    start_datetime=meeting_details['start_datetime'],
                    duration=meeting_details.get('duration', 60),
                    description=meeting_details.get('description', ''),
                    location=meeting_details.get('location', '')
                )
                
                logger.info(f"Calendar service result: {meeting_result}")
                
                if meeting_result.get("success"):
                    success_msg = f"✅ Meeting scheduled successfully!\n\n" \
                                f"📧 Voice Input: '{voice_text}'\n" \
                                f"📧 Participants: {', '.join(emails)}\n" \
                                f"📅 Meeting Details: {meeting_result.get('message', '')}\n" \
                                f"🔗 Meeting Link: {meeting_result.get('html_link', 'N/A')}"
                    logger.info(success_msg)
                    return CallToolResult(
                        content=[
                            TextContent(
                                type="text",
                                text=success_msg
                            )
                        ]
                    )
                else:
                    error_msg = f"❌ Failed to schedule meeting: {meeting_result.get('error', 'Unknown error')}\n\n" \
                              f"Voice Input: '{voice_text}'\n" \
                              f"Participants: {', '.join(emails)}"
                    logger.error(error_msg)
                    return CallToolResult(
                        content=[
                            TextContent(
                                type="text",
                                text=error_msg
                            )
                        ]
                    )
                    
            except Exception as calendar_error:
                error_msg = f"❌ Calendar service error: {str(calendar_error)}\n\n" \
                          f"Voice Input: '{voice_text}'\n" \
                          f"Participants: {', '.join(emails)}"
                logger.error(f"Calendar service error: {calendar_error}", exc_info=True)
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=error_msg
                        )
                    ]
                )
                
        except Exception as e:
            error_msg = f"❌ Hybrid voice scheduling error: {str(e)}"
            logger.error(f"Hybrid voice scheduling error: {e}", exc_info=True)
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=error_msg
                    )
                ]
            )

async def main():
    """Main entry point for the MCP server."""
    global auth_service, gmail_service, calendar_service, config
    
    # Load environment variables
    from dotenv import load_dotenv
    
    # Try to load from both locations
    if os.path.exists('.env'):
        load_dotenv('.env')
        logger.info("Loaded .env file from current directory")
    elif os.path.exists('../.env'):
        load_dotenv('../.env')
        logger.info("Loaded .env file from parent directory")
    else:
        logger.warning("No .env file found")
    
    # Check for ANTHROPIC_API_KEY
    anthropic_key = os.environ.get('ANTHROPIC_API_KEY')
    if not anthropic_key:
        logger.warning("ANTHROPIC_API_KEY not found in environment - AI features will be limited")
    else:
        logger.info("ANTHROPIC_API_KEY found successfully")
    
    # Load configuration
    config = load_config()
    
    # Initialize services with multiple potential token paths
    auth_service = AuthService(
        credentials_path="config/credentials.json", 
        token_path="config/token.json"
    )
    
    # Check if authenticated
    if not auth_service.is_authenticated():
        logger.error("Not authenticated! Please run the demo frontend first to authenticate.")
        
        # Print helpful debug info
        logger.info("Checking for token files in alternative locations:")
        demo_token_path = os.path.join(os.path.dirname(__file__), "..", "demo_frontend", "config", "token.json")
        if os.path.exists(demo_token_path):
            logger.info(f"Found token in demo frontend: {demo_token_path}")
        else:
            logger.info(f"No token found in demo frontend: {demo_token_path}")
            
        root_token_path = os.path.join(os.path.dirname(__file__), "..", "..", "config", "token.json")
        if os.path.exists(root_token_path):
            logger.info(f"Found token in root: {root_token_path}")
        else:
            logger.info(f"No token found in root: {root_token_path}")
        
        return
    
    credentials = auth_service.get_credentials()
    gmail_service = GmailService(credentials)
    calendar_service = CalendarService(credentials)
    
    # Create and run server
    server = GmailMCPServer()
    
    logger.info("Starting Gmail MCP Server...")
    
    # Create a simple socket-based server for MCP
    import socket
    import threading
    
    # Get host and port from config or use defaults
    host = os.environ.get('MCP_SERVER_HOST', 'localhost')
    port = int(os.environ.get('MCP_SERVER_PORT', 8080))
    
    # Create a socket server to handle MCP requests
    def run_socket_server():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((host, port))
            s.listen()
            logger.info(f"MCP Server started successfully on http://{host}:{port}")
            logger.info("Ready to process requests. Press Ctrl+C to stop.")
            
            while True:
                try:
                    conn, addr = s.accept()
                    logger.info(f"Connected by {addr}")
                    # Handle connection in a separate thread
                    threading.Thread(target=handle_connection, args=(conn,)).start()
                except KeyboardInterrupt:
                    logger.info("Server shutting down...")
                    break
                except Exception as e:
                    logger.error(f"Error in socket server: {e}")
    
    def handle_connection(conn):
        try:
            # Simple protocol: read request, process, send response
            with conn:
                data = conn.recv(4096)
                if data:
                    # Process MCP request
                    response = "MCP Server Response"
                    conn.sendall(response.encode())
        except Exception as e:
            logger.error(f"Error handling connection: {e}")
    
    # Start the socket server in a separate thread
    server_thread = threading.Thread(target=run_socket_server)
    server_thread.daemon = True
    server_thread.start()
    
    logger.info("Server thread started, waiting for connections...")
    
    # Keep the main thread alive
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Main thread received shutdown signal")
        return

if __name__ == "__main__":
    asyncio.run(main())
