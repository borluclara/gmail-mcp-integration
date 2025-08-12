"""
Gmail MCP Server implementation with proper MCP protocol support.
Starting with schedule_meeting functionality.
"""

import asyncio
import logging
import os
import sys
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Standard MCP imports
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, CallToolResult, TextContent, ListToolsResult
from mcp.server.models import InitializationOptions

from services.auth_service import AuthService
from services.gmail_services import GmailService
from services.calendar_service import CalendarService
from utils.config import load_config
from utils.helpers import parse_meeting_request, parse_hybrid_meeting_request

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GmailMCPServer:
    """Gmail MCP Server with proper protocol implementation."""
    
    def __init__(self):
        self.server = Server("gmail-mcp-server")
        self.auth_service = None
        self.gmail_service = None
        self.calendar_service = None
        self.config = None
        
        # Setup server handlers
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup MCP server handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> ListToolsResult:
            """List all available tools."""
            tools = [
                Tool(
                    name="schedule_meeting",
                    description="Schedule a meeting with participants using natural language. Example: 'Schedule meeting with john@example.com at 2pm tomorrow for 1 hour about project review'",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "request": {
                                "type": "string",
                                "description": "Natural language meeting request"
                            }
                        },
                        "required": ["request"]
                    }
                ),
                Tool(
                    name="draft_email_response",
                    description="Draft a response to an email based on its content. Supports different response types and custom instructions.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_id": {
                                "type": "string",
                                "description": "ID of the email to respond to"
                            },
                            "response_type": {
                                "type": "string",
                                "enum": ["accept", "decline", "question", "acknowledge", "professional", "brief", "detailed"],
                                "description": "Type of response to draft",
                                "default": "professional"
                            },
                            "custom_instruction": {
                                "type": "string",
                                "description": "Custom instruction for response (optional)"
                            }
                        },
                        "required": ["email_id", "response_type"]
                    }
                ),
                Tool(
                    name="list_upcoming_meetings",
                    description="List upcoming calendar meetings and events. Shows meeting details including title, time, participants, and location.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum number of meetings to return (default: 10)",
                                "default": 10,
                                "minimum": 1,
                                "maximum": 50
                            },
                            "days_ahead": {
                                "type": "integer",
                                "description": "Number of days ahead to look for meetings (default: 7)",
                                "default": 7,
                                "minimum": 1,
                                "maximum": 30
                            }
                        }
                    }
                ),
                Tool(
                    name="summarize_unread_emails",
                    description="Get a summary of all unread emails in the inbox. Shows key information and highlights important emails.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "max_emails": {
                                "type": "integer",
                                "description": "Maximum number of emails to summarize (default: 20)",
                                "default": 20,
                                "minimum": 1,
                                "maximum": 100
                            },
                            "include_spam": {
                                "type": "boolean",
                                "description": "Whether to include emails from spam folder (default: false)",
                                "default": False
                            }
                        }
                    }
                ),
                Tool(
                    name="send_email",
                    description="Send an email to one or more recipients. Supports plain text and HTML content with optional threading.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "to": {
                                "type": "string",
                                "description": "Recipient email address (or comma-separated list for multiple recipients)"
                            },
                            "subject": {
                                "type": "string",
                                "description": "Email subject line"
                            },
                            "body": {
                                "type": "string",
                                "description": "Email body content (plain text or HTML)"
                            },
                            "cc": {
                                "type": "string",
                                "description": "CC email addresses (comma-separated, optional)"
                            },
                            "bcc": {
                                "type": "string",
                                "description": "BCC email addresses (comma-separated, optional)"
                            },
                            "thread_id": {
                                "type": "string",
                                "description": "Thread ID for reply (optional)"
                            },
                            "is_html": {
                                "type": "boolean",
                                "description": "Whether the body contains HTML content (default: false)",
                                "default": False
                            }
                        },
                        "required": ["to", "subject", "body"]
                    }
                ),
                Tool(
                    name="get_email_details",
                    description="Get detailed information about a specific email including headers, body, attachments, and metadata.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_id": {
                                "type": "string",
                                "description": "The ID of the email to retrieve details for"
                            },
                            "include_body": {
                                "type": "boolean",
                                "description": "Whether to include the full email body (default: true)",
                                "default": True
                            },
                            "include_headers": {
                                "type": "boolean",
                                "description": "Whether to include email headers (default: false)",
                                "default": False
                            }
                        },
                        "required": ["email_id"]
                    }
                ),
                Tool(
                    name="search_emails",
                    description="Search for emails using Gmail's powerful query syntax. Supports filters like from:, to:, subject:, has:attachment, is:unread, before:, after:, and more.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Gmail search query using Gmail search syntax (e.g., 'from:example@email.com subject:meeting', 'is:unread has:attachment', 'after:2023/01/01 before:2023/12/31')"
                            },
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum number of emails to return (1-100, default: 20)",
                                "minimum": 1,
                                "maximum": 100,
                                "default": 20
                            },
                            "include_spam_trash": {
                                "type": "boolean",
                                "description": "Whether to include emails from spam and trash folders (default: false)",
                                "default": False
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="mark_emails_read",
                    description="Mark one or more emails as read using their message IDs. Can mark individual emails or multiple emails at once.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_ids": {
                                "type": "array",
                                "items": {
                                    "type": "string"
                                },
                                "description": "List of email IDs to mark as read. Can be a single ID or multiple IDs."
                            },
                            "mark_thread": {
                                "type": "boolean",
                                "description": "Whether to mark the entire email thread as read (default: false)",
                                "default": False
                            }
                        },
                        "required": ["email_ids"]
                    }
                )
            ]
            logger.info(f"Listing {len(tools)} available tools")
            return ListToolsResult(tools=tools)
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """Handle tool execution requests."""
            logger.info(f"Calling tool: {name} with arguments: {arguments}")
            
            if name == "schedule_meeting":
                return await self._handle_schedule_meeting(arguments)
            elif name == "draft_email_response":
                return await self._handle_draft_email_response(arguments)
            elif name == "list_upcoming_meetings":
                return await self._handle_list_upcoming_meetings(arguments)
            elif name == "summarize_unread_emails":
                return await self._handle_summarize_unread_emails(arguments)
            elif name == "send_email":
                return await self._handle_send_email(arguments)
            elif name == "get_email_details":
                return await self._handle_get_email_details(arguments)
            elif name == "search_emails":
                return await self._handle_search_emails(arguments)
            elif name == "mark_emails_read":
                return await self._handle_mark_emails_read(arguments)
            elif name == "hybrid_voice_schedule_meeting":
                return await self._handle_hybrid_voice_schedule_meeting(arguments)
            else:
                error_msg = f"Unknown tool: {name}"
                logger.error(error_msg)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )
    
    async def _handle_schedule_meeting(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle schedule meeting requests."""
        try:
            request = arguments.get("request", "")
            if not request:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Missing 'request' parameter")],
                    isError=True
                )
            
            logger.info(f"Processing meeting request: {request}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Parse the meeting request
            meeting_details = parse_meeting_request(request)
            if not meeting_details:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Could not parse meeting request. Please provide more details like participants, time, and topic.")],
                    isError=True
                )
            
            logger.info(f"Parsed meeting details: {meeting_details}")
            
            # Validate required fields
            required_fields = ['participants', 'start_time', 'end_time', 'subject']
            missing_fields = [field for field in required_fields if not meeting_details.get(field)]
            
            if missing_fields:
                return CallToolResult(
                    content=[TextContent(type="text", text=f"Error: Missing required information: {', '.join(missing_fields)}")],
                    isError=True
                )
            
            # Create the calendar event using existing service method
            created_event = await self._create_calendar_event_via_service(meeting_details)
            
            if created_event:
                # Format response
                event_link = created_event.get('link', 'No link available')
                meet_link = ""
                if created_event.get('meet_link'):
                    meet_link = f"\nGoogle Meet: {created_event['meet_link']}"
                
                response_text = f"""Meeting scheduled successfully!
                
📅 **{meeting_details['subject']}**
🕐 **Time:** {meeting_details['start_time'].strftime('%Y-%m-%d %I:%M %p')} - {meeting_details['end_time'].strftime('%I:%M %p')}
👥 **Participants:** {', '.join(meeting_details['participants'])}
🔗 **Calendar Link:** {event_link}{meet_link}

All participants will receive calendar invitations via email."""
                
                return CallToolResult(
                    content=[TextContent(type="text", text=response_text)]
                )
            else:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Failed to create calendar event")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in schedule_meeting: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"Error: {str(e)}")],
                isError=True
            )
    
    async def _create_calendar_event_via_service(self, meeting_details: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a calendar event using the existing calendar service method."""
        try:
            # Calculate duration
            duration_minutes = int((meeting_details['end_time'] - meeting_details['start_time']).total_seconds() / 60)
            
            # Use the existing schedule_meeting method
            created_event = self.calendar_service.schedule_meeting(
                title=meeting_details['subject'],
                participants=meeting_details['participants'],
                start_datetime=meeting_details['start_time'].isoformat(),
                duration=duration_minutes,
                description=meeting_details.get('description', ''),
                location=meeting_details.get('location', '')
            )
            
            logger.info(f"Calendar event created successfully: {created_event.get('id', 'unknown')}")
            return created_event
        except Exception as e:
            logger.error(f"Failed to create calendar event: {e}")
            return None
    
    async def _handle_hybrid_voice_schedule_meeting(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle hybrid voice schedule meeting requests."""
        try:
            emails = arguments.get("emails", [])
            voice_text = arguments.get("voice_text", "")
            
            if not emails:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Missing 'emails' parameter")],
                    isError=True
                )
            
            if not voice_text:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Missing 'voice_text' parameter")],
                    isError=True
                )
            
            logger.info(f"Processing hybrid voice meeting request with {len(emails)} emails and voice: {voice_text}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Parse the hybrid meeting request
            meeting_details = parse_hybrid_meeting_request(voice_text, emails)
            if not meeting_details:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Could not parse meeting details from voice command. Please try again with clearer instructions.")],
                    isError=True
                )
            
            logger.info(f"Parsed meeting details: {meeting_details}")
            
            # Create the calendar event using the calendar service
            try:
                created_event = self.calendar_service.schedule_meeting(
                    title=meeting_details['title'],
                    participants=meeting_details['participants'],
                    start_datetime=meeting_details['start_datetime'],
                    duration=meeting_details['duration'],
                    description=meeting_details.get('description', ''),
                    location=meeting_details.get('location', '')
                )
                
                if created_event:
                    # Format success response
                    success_message = f"✅ Meeting scheduled successfully!\n\n"
                    success_message += f"📅 **{meeting_details['title']}**\n"
                    success_message += f"👥 Participants: {', '.join(meeting_details['participants'])}\n"
                    success_message += f"🕐 Time: {meeting_details['start_datetime']}\n"
                    success_message += f"⏱️ Duration: {meeting_details['duration']} minutes\n"
                    
                    if meeting_details.get('description'):
                        success_message += f"📝 Description: {meeting_details['description']}\n"
                    
                    success_message += f"\n🔗 Event ID: {created_event.get('id', 'N/A')}"
                    
                    logger.info(f"Hybrid voice meeting scheduled successfully: {created_event.get('id')}")
                    return CallToolResult(
                        content=[TextContent(type="text", text=success_message)]
                    )
                else:
                    return CallToolResult(
                        content=[TextContent(type="text", text="Error: Failed to create calendar event. Please check your calendar permissions.")],
                        isError=True
                    )
                    
            except Exception as calendar_error:
                logger.error(f"Calendar service error: {calendar_error}")
                return CallToolResult(
                    content=[TextContent(type="text", text=f"Error creating calendar event: {str(calendar_error)}")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in hybrid voice schedule meeting: {e}")
            return CallToolResult(
                content=[TextContent(type="text", text=f"Error: {str(e)}")],
                isError=True
            )
    
    async def _handle_draft_email_response(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle draft email response requests."""
        try:
            email_id = arguments.get("email_id", "")
            response_type = arguments.get("response_type", "professional")
            custom_instruction = arguments.get("custom_instruction", "")
            
            if not email_id:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Missing 'email_id' parameter")],
                    isError=True
                )
            
            logger.info(f"Processing email response request for email ID: {email_id}, type: {response_type}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Get the original email details
            original_email = self.gmail_service.get_email_details(email_id)
            if not original_email:
                return CallToolResult(
                    content=[TextContent(type="text", text=f"Error: Could not retrieve email with ID: {email_id}")],
                    isError=True
                )
            
            logger.info(f"Retrieved email: Subject='{original_email.get('subject', 'No Subject')}', From='{original_email.get('sender', 'Unknown')}'")
            
            # Draft the response using the Gmail service
            drafted_response = await self._create_email_draft(email_id, response_type, custom_instruction, original_email)
            
            if drafted_response:
                response_text = f"""Email response drafted successfully!

📧 **Original Email**
   From: {original_email.get('sender', 'Unknown')}
   Subject: {original_email.get('subject', 'No Subject')}
   Date: {original_email.get('date', 'Unknown')}

📝 **Response Type**: {response_type.title()}
📄 **Draft ID**: {drafted_response.get('draft_id', 'N/A')}

💬 **Drafted Response**:
{drafted_response.get('content', 'No content available')}

📋 **Thread ID**: {drafted_response.get('thread_id', 'N/A')}
📌 **Status**: Ready to send (saved as draft)"""

                if custom_instruction:
                    response_text += f"\n🎯 **Custom Instruction Applied**: {custom_instruction}"
                
                return CallToolResult(
                    content=[TextContent(type="text", text=response_text)]
                )
            else:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Failed to create email draft")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in draft_email_response: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"Error: {str(e)}")],
                isError=True
            )
    
    async def _create_email_draft(self, email_id: str, response_type: str, custom_instruction: str, original_email: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create an email draft using the Gmail service."""
        try:
            # Use the existing Gmail service method if it exists
            if hasattr(self.gmail_service, 'draft_email_response'):
                result = self.gmail_service.draft_email_response(
                    email_id=email_id,
                    response_type=response_type,
                    custom_instruction=custom_instruction
                )
                if result.get('success'):
                    return result
            
            # Otherwise, create the draft manually
            return await self._create_draft_manually(email_id, response_type, custom_instruction, original_email)
            
        except Exception as e:
            logger.error(f"Failed to create email draft: {e}")
            return None
    
    async def _create_draft_manually(self, email_id: str, response_type: str, custom_instruction: str, original_email: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create an email draft manually."""
        try:
            # Response templates
            response_templates = {
                "accept": "Thank you for your email. I would be happy to accept your invitation/request.",
                "decline": "Thank you for your email. Unfortunately, I won't be able to accommodate this request at this time.",
                "question": "Thank you for your email. I have a few questions regarding your request that I'd like to clarify.",
                "acknowledge": "Thank you for your email. I acknowledge receipt and will review this accordingly.",
                "professional": "Thank you for your email. I appreciate you reaching out.",
                "brief": "Thanks for your email. I'll review this and get back to you.",
                "detailed": "Thank you for taking the time to send this email. I appreciate the detailed information you've provided and will give it the attention it deserves."
            }
            
            # Get base response
            base_response = response_templates.get(response_type, response_templates["professional"])
            
            # Apply custom instruction if provided
            if custom_instruction:
                response_content = f"{base_response}\n\n{custom_instruction}\n\nBest regards"
            else:
                response_content = f"{base_response}\n\nBest regards"
            
            # Prepare reply subject
            original_subject = original_email.get('subject', '')
            reply_subject = original_subject
            if not reply_subject.lower().startswith('re:'):
                reply_subject = f"Re: {reply_subject}"
            
            # Create draft via Gmail API
            draft_body = {
                'message': {
                    'to': [{'email': original_email.get('sender', '')}],
                    'subject': reply_subject,
                    'body': {
                        'content': response_content,
                        'contentType': 'TEXT'
                    },
                    'threadId': original_email.get('thread_id', '')
                }
            }
            
            # Create the draft
            service = self.gmail_service.service
            draft = service.users().drafts().create(
                userId='me',
                body=draft_body
            ).execute()
            
            draft_id = draft.get('id')
            logger.info(f"Draft created successfully with ID: {draft_id}")
            
            return {
                "success": True,
                "draft_id": draft_id,
                "content": response_content,
                "subject": reply_subject,
                "thread_id": original_email.get('thread_id', ''),
                "response_type": response_type
            }
            
        except Exception as e:
            logger.error(f"Error creating draft manually: {e}")
            return None
    
    async def _handle_list_upcoming_meetings(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle list upcoming meetings requests."""
        try:
            max_results = arguments.get("max_results", 10)
            days_ahead = arguments.get("days_ahead", 7)
            
            # Validate parameters
            if max_results < 1 or max_results > 50:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: max_results must be between 1 and 50")],
                    isError=True
                )
            
            if days_ahead < 1 or days_ahead > 30:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: days_ahead must be between 1 and 30")],
                    isError=True
                )
            
            logger.info(f"Listing upcoming meetings: max_results={max_results}, days_ahead={days_ahead}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Get upcoming meetings from calendar service
            try:
                upcoming_meetings = self.calendar_service.list_upcoming_meetings(max_results=max_results)
                
                if not upcoming_meetings:
                    return CallToolResult(
                        content=[TextContent(type="text", text="📅 No upcoming meetings found in the next {} days.".format(days_ahead))]
                    )
                
                # Format the meetings response
                response_text = f"📅 **Upcoming Meetings** (Next {days_ahead} days)\n\n"
                
                for i, meeting in enumerate(upcoming_meetings, 1):
                    meeting_title = meeting.get('title', 'Untitled Meeting')
                    meeting_time = meeting.get('start_time', 'Unknown time')
                    meeting_end = meeting.get('end_time', '')
                    participants = meeting.get('attendees', [])
                    location = meeting.get('location', '')
                    meet_link = meeting.get('meet_link', '')
                    
                    response_text += f"**{i}. {meeting_title}**\n"
                    response_text += f"🕐 **Time:** {meeting_time}"
                    if meeting_end:
                        response_text += f" - {meeting_end}"
                    response_text += "\n"
                    
                    if participants:
                        participant_list = ", ".join([p.get('email', p) if isinstance(p, dict) else str(p) for p in participants[:3]])
                        if len(participants) > 3:
                            participant_list += f" and {len(participants) - 3} more"
                        response_text += f"👥 **Participants:** {participant_list}\n"
                    
                    if location:
                        response_text += f"📍 **Location:** {location}\n"
                    
                    if meet_link:
                        response_text += f"🔗 **Google Meet:** {meet_link}\n"
                    
                    response_text += "\n"
                
                response_text += f"📊 **Total:** {len(upcoming_meetings)} meeting(s) found"
                
                logger.info(f"Successfully listed {len(upcoming_meetings)} upcoming meetings")
                return CallToolResult(
                    content=[TextContent(type="text", text=response_text)]
                )
                
            except Exception as calendar_error:
                error_msg = f"Error retrieving meetings from calendar: {str(calendar_error)}"
                logger.error(f"Calendar service error: {calendar_error}", exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in list_upcoming_meetings: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"Error: {str(e)}")],
                isError=True
            )
    
    async def _handle_summarize_unread_emails(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle summarize unread emails requests."""
        try:
            max_emails = arguments.get("max_emails", 20)
            include_spam = arguments.get("include_spam", False)
            
            # Validate parameters
            if max_emails < 1 or max_emails > 100:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: max_emails must be between 1 and 100")],
                    isError=True
                )
            
            logger.info(f"Summarizing unread emails: max_emails={max_emails}, include_spam={include_spam}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Get unread emails from Gmail service
            try:
                unread_emails = await self._get_unread_emails(max_emails, include_spam)
                
                if not unread_emails:
                    return CallToolResult(
                        content=[TextContent(type="text", text="📧 No unread emails found in your inbox.")]
                    )
                
                # Generate summary
                summary_text = f"📧 **Unread Email Summary** ({len(unread_emails)} emails)\n\n"
                
                # Categorize emails
                important_emails = []
                regular_emails = []
                
                for email in unread_emails:
                    sender = email.get('sender', 'Unknown Sender')
                    subject = email.get('subject', 'No Subject')
                    snippet = email.get('snippet', '')
                    date = email.get('date', 'Unknown Date')
                    
                    # Simple importance detection (this could be enhanced with AI)
                    is_important = any(keyword in subject.lower() for keyword in 
                                     ['urgent', 'important', 'asap', 'deadline', 'meeting', 'calendar', 'invite'])
                    
                    email_info = {
                        'sender': sender,
                        'subject': subject,
                        'snippet': snippet[:100] + '...' if len(snippet) > 100 else snippet,
                        'date': date,
                        'id': email.get('id', '')
                    }
                    
                    if is_important:
                        important_emails.append(email_info)
                    else:
                        regular_emails.append(email_info)
                
                # Add important emails section
                if important_emails:
                    summary_text += "🚨 **Important/Urgent Emails**\n\n"
                    for i, email in enumerate(important_emails[:5], 1):  # Show max 5 important
                        summary_text += f"**{i}. {email['subject']}**\n"
                        summary_text += f"📧 From: {email['sender']}\n"
                        summary_text += f"📅 Date: {email['date']}\n"
                        summary_text += f"💬 Preview: {email['snippet']}\n\n"
                
                # Add regular emails section
                if regular_emails:
                    summary_text += "📬 **Other Unread Emails**\n\n"
                    for i, email in enumerate(regular_emails[:10], 1):  # Show max 10 regular
                        summary_text += f"**{i}. {email['subject']}**\n"
                        summary_text += f"📧 From: {email['sender']}\n"
                        summary_text += f"📅 Date: {email['date']}\n"
                        if email['snippet']:
                            summary_text += f"💬 Preview: {email['snippet']}\n"
                        summary_text += "\n"
                
                # Add summary statistics
                summary_text += f"📊 **Summary Statistics**\n"
                summary_text += f"• Total unread: {len(unread_emails)} emails\n"
                summary_text += f"• Important/Urgent: {len(important_emails)} emails\n"
                summary_text += f"• Regular: {len(regular_emails)} emails\n"
                
                if len(unread_emails) > max_emails:
                    summary_text += f"• Showing first {max_emails} emails (limit reached)\n"
                
                logger.info(f"Successfully summarized {len(unread_emails)} unread emails")
                return CallToolResult(
                    content=[TextContent(type="text", text=summary_text)]
                )
                
            except Exception as gmail_error:
                error_msg = f"Error retrieving emails from Gmail: {str(gmail_error)}"
                logger.error(f"Gmail service error: {gmail_error}", exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in summarize_unread_emails: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"Error: {str(e)}")],
                isError=True
            )
    
    async def _get_unread_emails(self, max_emails: int, include_spam: bool) -> List[Dict[str, Any]]:
        """Get unread emails from Gmail service."""
        try:
            # Use Gmail service to get unread emails
            query = "is:unread"
            if not include_spam:
                query += " -in:spam"
            
            # Get the emails
            emails = self.gmail_service.search_emails(query=query, max_results=max_emails)
            
            # Format the emails for summary
            formatted_emails = []
            for email in emails:
                if isinstance(email, dict):
                    formatted_emails.append(email)
                else:
                    # If it's not a dict, try to get details
                    email_details = self.gmail_service.get_email_details(str(email))
                    if email_details:
                        formatted_emails.append(email_details)
            
            return formatted_emails
            
        except Exception as e:
            logger.error(f"Error getting unread emails: {e}")
            return []
    
    async def _handle_send_email(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle send email requests."""
        try:
            # Get required parameters
            to = arguments.get("to", "")
            subject = arguments.get("subject", "")
            body = arguments.get("body", "")
            
            # Get optional parameters
            cc = arguments.get("cc", "")
            bcc = arguments.get("bcc", "")
            thread_id = arguments.get("thread_id", "")
            is_html = arguments.get("is_html", False)
            
            # Validate required parameters
            if not to.strip():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'to' parameter is required (recipient email address)")],
                    isError=True
                )
            
            if not subject.strip():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'subject' parameter is required (email subject)")],
                    isError=True
                )
            
            if not body.strip():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'body' parameter is required (email content)")],
                    isError=True
                )
            
            logger.info(f"Sending email to: {to}, subject: {subject}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Parse email addresses
            to_emails = [email.strip() for email in to.split(',') if email.strip()]
            cc_emails = [email.strip() for email in cc.split(',') if email.strip()] if cc else []
            bcc_emails = [email.strip() for email in bcc.split(',') if email.strip()] if bcc else []
            
            # Validate email addresses (basic validation)
            all_emails = to_emails + cc_emails + bcc_emails
            for email in all_emails:
                if '@' not in email or '.' not in email:
                    return CallToolResult(
                        content=[TextContent(type="text", text=f"Error: Invalid email address format: {email}")],
                        isError=True
                    )
            
            # Send email using Gmail service
            try:
                result = await self._send_email_via_service(
                    to_emails=to_emails,
                    subject=subject,
                    body=body,
                    cc_emails=cc_emails,
                    bcc_emails=bcc_emails,
                    thread_id=thread_id,
                    is_html=is_html
                )
                
                if result and result.get('success'):
                    # Format success response
                    response_text = f"✅ **Email sent successfully!**\n\n"
                    response_text += f"📧 **To:** {', '.join(to_emails)}\n"
                    if cc_emails:
                        response_text += f"📧 **CC:** {', '.join(cc_emails)}\n"
                    if bcc_emails:
                        response_text += f"📧 **BCC:** {', '.join(bcc_emails)}\n"
                    response_text += f"📝 **Subject:** {subject}\n"
                    response_text += f"💌 **Message ID:** {result.get('message_id', 'N/A')}\n"
                    if thread_id:
                        response_text += f"🧵 **Thread ID:** {thread_id}\n"
                    response_text += f"📄 **Content Type:** {'HTML' if is_html else 'Plain Text'}\n"
                    response_text += f"📊 **Body Length:** {len(body)} characters\n\n"
                    response_text += f"🎯 **Status:** Message delivered to Gmail outbox"
                    
                    logger.info(f"Email sent successfully: {result.get('message_id', 'unknown')}")
                    return CallToolResult(
                        content=[TextContent(type="text", text=response_text)]
                    )
                else:
                    error_msg = f"Failed to send email: {result.get('error', 'Unknown error')}"
                    logger.error(error_msg)
                    return CallToolResult(
                        content=[TextContent(type="text", text=f"❌ {error_msg}")],
                        isError=True
                    )
                    
            except Exception as gmail_error:
                error_msg = f"Gmail service error: {str(gmail_error)}"
                logger.error(f"Gmail service error: {gmail_error}", exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=f"❌ {error_msg}")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in send_email: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"❌ Error: {str(e)}")],
                isError=True
            )
    
    async def _send_email_via_service(self, to_emails: List[str], subject: str, body: str, 
                                    cc_emails: List[str] = None, bcc_emails: List[str] = None,
                                    thread_id: str = "", is_html: bool = False) -> Optional[Dict[str, Any]]:
        """Send email using the Gmail service."""
        try:
            # Prepare email data
            email_data = {
                'to': to_emails,
                'subject': subject,
                'body': body,
                'is_html': is_html
            }
            
            if cc_emails:
                email_data['cc'] = cc_emails
            if bcc_emails:
                email_data['bcc'] = bcc_emails
            if thread_id:
                email_data['thread_id'] = thread_id
            
            # Check if Gmail service has send_email method
            if hasattr(self.gmail_service, 'send_email'):
                result = self.gmail_service.send_email(**email_data)
                return result
            else:
                # Use the manual email sending approach
                return await self._send_email_manually(email_data)
            
        except Exception as e:
            logger.error(f"Error sending email via service: {e}")
            return {"success": False, "error": str(e)}
    
    async def _send_email_manually(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send email manually using Gmail API."""
        try:
            import base64
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            # Create message
            if email_data.get('is_html'):
                message = MIMEMultipart('alternative')
                html_part = MIMEText(email_data['body'], 'html')
                message.attach(html_part)
            else:
                message = MIMEText(email_data['body'], 'plain')
            
            message['to'] = ', '.join(email_data['to'])
            message['subject'] = email_data['subject']
            
            if email_data.get('cc'):
                message['cc'] = ', '.join(email_data['cc'])
            if email_data.get('bcc'):
                message['bcc'] = ', '.join(email_data['bcc'])
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            # Prepare Gmail API request
            send_message = {
                'raw': raw_message
            }
            
            if email_data.get('thread_id'):
                send_message['threadId'] = email_data['thread_id']
            
            # Send via Gmail API
            service = self.gmail_service.service
            result = service.users().messages().send(
                userId='me',
                body=send_message
            ).execute()
            
            return {
                "success": True,
                "message_id": result.get('id'),
                "thread_id": result.get('threadId'),
                "label_ids": result.get('labelIds', [])
            }
            
        except Exception as e:
            logger.error(f"Error sending email manually: {e}")
            return {"success": False, "error": str(e)}
    
    async def _handle_get_email_details(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle get email details requests."""
        try:
            # Get required parameters
            email_id = arguments.get("email_id", "")
            include_body = arguments.get("include_body", True)
            include_headers = arguments.get("include_headers", False)
            
            # Validate required parameters
            if not email_id.strip():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'email_id' parameter is required")],
                    isError=True
                )
            
            logger.info(f"Getting email details for ID: {email_id}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Get email details from Gmail service
            try:
                email_details = await self._get_email_details_via_service(email_id, include_body, include_headers)
                
                if not email_details:
                    return CallToolResult(
                        content=[TextContent(type="text", text=f"❌ Email not found with ID: {email_id}")],
                        isError=True
                    )
                
                # Format the email details response
                response_text = f"📧 **Email Details**\n\n"
                
                # Basic information
                response_text += f"🆔 **Email ID:** `{email_id}`\n"
                response_text += f"📝 **Subject:** {email_details.get('subject', 'No Subject')}\n"
                response_text += f"📧 **From:** {email_details.get('sender', 'Unknown Sender')}\n"
                
                # Recipients
                to_list = email_details.get('to', [])
                if to_list:
                    if isinstance(to_list, list):
                        response_text += f"📨 **To:** {', '.join(to_list)}\n"
                    else:
                        response_text += f"📨 **To:** {to_list}\n"
                
                cc_list = email_details.get('cc', [])
                if cc_list:
                    if isinstance(cc_list, list):
                        response_text += f"📧 **CC:** {', '.join(cc_list)}\n"
                    else:
                        response_text += f"📧 **CC:** {cc_list}\n"
                
                # Date and time
                response_text += f"📅 **Date:** {email_details.get('date', 'Unknown Date')}\n"
                
                # Thread and message info
                thread_id = email_details.get('thread_id', '')
                if thread_id:
                    response_text += f"🧵 **Thread ID:** `{thread_id}`\n"
                
                # Labels
                labels = email_details.get('labels', [])
                if labels:
                    response_text += f"🏷️ **Labels:** {', '.join(labels)}\n"
                
                # Read status
                is_unread = email_details.get('is_unread', False)
                response_text += f"👁️ **Status:** {'Unread' if is_unread else 'Read'}\n"
                
                # Attachments
                attachments = email_details.get('attachments', [])
                if attachments:
                    response_text += f"📎 **Attachments:** {len(attachments)} file(s)\n"
                    for attachment in attachments[:3]:  # Show max 3 attachments
                        att_name = attachment.get('filename', 'Unknown')
                        att_size = attachment.get('size', 'Unknown size')
                        response_text += f"   • {att_name} ({att_size})\n"
                    if len(attachments) > 3:
                        response_text += f"   • ... and {len(attachments) - 3} more\n"
                
                # Body content
                if include_body:
                    body = email_details.get('body', '')
                    if body:
                        # Truncate body if too long
                        max_body_length = 1000
                        if len(body) > max_body_length:
                            body = body[:max_body_length] + "... [truncated]"
                        
                        response_text += f"\n💬 **Email Body:**\n"
                        response_text += f"```\n{body}\n```\n"
                    else:
                        response_text += f"\n💬 **Email Body:** [No content or HTML only]\n"
                
                # Headers (if requested)
                if include_headers:
                    headers = email_details.get('headers', {})
                    if headers:
                        response_text += f"\n📋 **Email Headers:**\n"
                        for header_name, header_value in headers.items():
                            if header_name.lower() in ['message-id', 'references', 'in-reply-to', 'content-type', 'mime-version']:
                                response_text += f"   • **{header_name}:** {header_value}\n"
                
                # Snippet
                snippet = email_details.get('snippet', '')
                if snippet and not include_body:
                    response_text += f"\n📄 **Preview:** {snippet}\n"
                
                logger.info(f"Successfully retrieved email details for ID: {email_id}")
                return CallToolResult(
                    content=[TextContent(type="text", text=response_text)]
                )
                
            except Exception as gmail_error:
                error_msg = f"Error retrieving email from Gmail: {str(gmail_error)}"
                logger.error(f"Gmail service error: {gmail_error}", exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=f"❌ {error_msg}")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in get_email_details: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"❌ Error: {str(e)}")],
                isError=True
            )
    
    async def _get_email_details_via_service(self, email_id: str, include_body: bool, include_headers: bool) -> Optional[Dict[str, Any]]:
        """Get email details using the Gmail service."""
        try:
            # Use the existing Gmail service method
            email_details = self.gmail_service.get_email_details(email_id)
            
            if not email_details:
                return None
            
            # If headers are requested but not included, try to get them
            if include_headers and 'headers' not in email_details:
                try:
                    # Get raw email data for headers
                    service = self.gmail_service.service
                    message = service.users().messages().get(
                        userId='me',
                        id=email_id,
                        format='full'
                    ).execute()
                    
                    # Extract headers
                    headers = {}
                    if 'payload' in message and 'headers' in message['payload']:
                        for header in message['payload']['headers']:
                            headers[header['name']] = header['value']
                    
                    email_details['headers'] = headers
                    
                except Exception as header_error:
                    logger.warning(f"Could not retrieve headers: {header_error}")
                    email_details['headers'] = {}
            
            return email_details
            
        except Exception as e:
            logger.error(f"Error getting email details via service: {e}")
            return None
    
    async def _handle_search_emails(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle search emails requests."""
        try:
            # Get required and optional parameters
            query = arguments.get("query", "")
            max_results = arguments.get("max_results", 20)
            include_spam_trash = arguments.get("include_spam_trash", False)
            
            # Validate required parameters
            if not query.strip():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'query' parameter is required")],
                    isError=True
                )
            
            # Validate max_results
            if not isinstance(max_results, int) or max_results < 1 or max_results > 100:
                max_results = 20
                logger.warning(f"Invalid max_results, using default: {max_results}")
            
            logger.info(f"Searching emails with query: '{query}', max_results: {max_results}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Search emails using Gmail service
            try:
                search_results = await self._search_emails_via_service(query, max_results, include_spam_trash)
                
                if not search_results or not search_results.get('emails'):
                    return CallToolResult(
                        content=[TextContent(type="text", text=f"🔍 No emails found matching query: '{query}'")]
                    )
                
                emails = search_results['emails']
                total_found = search_results.get('total_count', len(emails))
                
                # Format the search results response
                response_text = f"🔍 **Email Search Results**\n\n"
                response_text += f"📝 **Query:** `{query}`\n"
                response_text += f"📊 **Results:** Found {total_found} email(s), showing {len(emails)}\n"
                
                if include_spam_trash:
                    response_text += f"🗑️ **Scope:** Including spam and trash folders\n"
                else:
                    response_text += f"📧 **Scope:** Excluding spam and trash folders\n"
                
                response_text += f"\n📋 **Email List:**\n"
                
                for i, email in enumerate(emails, 1):
                    # Basic email info
                    email_id = email.get('id', 'Unknown ID')
                    subject = email.get('subject', 'No Subject')
                    sender = email.get('from', 'Unknown Sender')
                    date = email.get('date', 'Unknown Date')
                    
                    # Status indicators
                    is_unread = email.get('is_unread', False)
                    has_attachments = email.get('has_attachments', False)
                    
                    status_icons = []
                    if is_unread:
                        status_icons.append("🔴")
                    if has_attachments:
                        status_icons.append("📎")
                    
                    status_str = " ".join(status_icons) + " " if status_icons else ""
                    
                    response_text += f"\n**{i}.** {status_str}📧\n"
                    response_text += f"   **From:** {sender}\n"
                    response_text += f"   **Subject:** {subject}\n"
                    response_text += f"   **Date:** {date}\n"
                    response_text += f"   **ID:** `{email_id}`\n"
                    
                    # Add snippet if available
                    snippet = email.get('snippet', '')
                    if snippet:
                        # Truncate snippet if too long
                        max_snippet_length = 100
                        if len(snippet) > max_snippet_length:
                            snippet = snippet[:max_snippet_length] + "..."
                        response_text += f"   **Preview:** {snippet}\n"
                    
                    # Add labels if available
                    labels = email.get('labels', [])
                    important_labels = [label for label in labels if label.upper() not in ['INBOX', 'SENT', 'DRAFT', 'TRASH', 'SPAM']]
                    if important_labels:
                        response_text += f"   **Labels:** {', '.join(important_labels)}\n"
                
                # Add helpful tips
                response_text += f"\n💡 **Search Tips:**\n"
                response_text += f"• Use `from:email@domain.com` to search by sender\n"
                response_text += f"• Use `subject:keyword` to search by subject\n"
                response_text += f"• Use `is:unread` or `is:read` for read status\n"
                response_text += f"• Use `has:attachment` for emails with attachments\n"
                response_text += f"• Use `after:2023/01/01` or `before:2023/12/31` for date ranges\n"
                response_text += f"• Use `in:inbox`, `in:sent`, or `in:trash` for specific folders\n"
                
                # Add instructions for getting details
                if emails:
                    response_text += f"\n🔧 **Next Steps:**\n"
                    response_text += f"• Use `get_email_details` with any of the email IDs above for full details\n"
                    response_text += f"• Use `mark_emails_read` to mark emails as read\n"
                
                logger.info(f"Successfully searched emails, found {len(emails)} results")
                return CallToolResult(
                    content=[TextContent(type="text", text=response_text)]
                )
                
            except Exception as gmail_error:
                error_msg = f"Error searching emails via Gmail: {str(gmail_error)}"
                logger.error(f"Gmail service error: {gmail_error}", exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=f"❌ {error_msg}")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in search_emails: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"❌ Error: {str(e)}")],
                isError=True
            )
    
    async def _search_emails_via_service(self, query: str, max_results: int, include_spam_trash: bool) -> Optional[Dict[str, Any]]:
        """Search emails using the Gmail service."""
        try:
            # Use the existing Gmail service method to search emails
            search_results = self.gmail_service.search_emails(
                query=query,
                max_results=max_results,
                include_spam_trash=include_spam_trash
            )
            
            if not search_results:
                return {'emails': [], 'total_count': 0}
            
            # If the service returns a list directly, wrap it in the expected format
            if isinstance(search_results, list):
                return {
                    'emails': search_results,
                    'total_count': len(search_results)
                }
            
            # If the service returns a dict, return as-is
            return search_results
            
        except Exception as e:
            logger.error(f"Error searching emails via service: {e}")
            # If the Gmail service doesn't have a search_emails method, use the raw API
            try:
                service = self.gmail_service.service
                
                # Perform the search
                search_query = query
                if not include_spam_trash:
                    # Add exclusions for spam and trash if not explicitly included
                    if 'in:spam' not in query.lower() and 'in:trash' not in query.lower():
                        search_query = f"{query} -in:spam -in:trash"
                
                results = service.users().messages().list(
                    userId='me',
                    q=search_query,
                    maxResults=max_results
                ).execute()
                
                messages = results.get('messages', [])
                
                if not messages:
                    return {'emails': [], 'total_count': 0}
                
                # Get details for each message
                emails = []
                for msg in messages:
                    try:
                        # Get basic email details
                        email_details = self.gmail_service.get_email_details(msg['id'])
                        if email_details:
                            emails.append(email_details)
                    except Exception as detail_error:
                        logger.warning(f"Could not get details for email {msg['id']}: {detail_error}")
                        # Add basic info if details fail
                        emails.append({
                            'id': msg['id'],
                            'subject': 'Could not retrieve details',
                            'from': 'Unknown',
                            'date': 'Unknown',
                            'is_unread': False,
                            'has_attachments': False
                        })
                
                total_count = results.get('resultSizeEstimate', len(emails))
                
                return {
                    'emails': emails,
                    'total_count': total_count
                }
                
            except Exception as api_error:
                logger.error(f"Error using Gmail API directly: {api_error}")
                return None
    
    async def _handle_mark_emails_read(self, arguments: Dict[str, Any]) -> CallToolResult:
        """Handle mark emails as read requests."""
        try:
            # Get required and optional parameters
            email_ids = arguments.get("email_ids", [])
            mark_thread = arguments.get("mark_thread", False)
            
            # Validate required parameters
            if not email_ids:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'email_ids' parameter is required and must be a non-empty list")],
                    isError=True
                )
            
            # Ensure email_ids is a list
            if isinstance(email_ids, str):
                email_ids = [email_ids]
            elif not isinstance(email_ids, list):
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: 'email_ids' must be a string or list of strings")],
                    isError=True
                )
            
            # Filter out empty IDs
            valid_email_ids = [email_id.strip() for email_id in email_ids if email_id and email_id.strip()]
            
            if not valid_email_ids:
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: No valid email IDs provided")],
                    isError=True
                )
            
            logger.info(f"Marking {len(valid_email_ids)} emails as read, mark_thread: {mark_thread}")
            
            # Check if services are initialized
            if not self._check_services():
                return CallToolResult(
                    content=[TextContent(type="text", text="Error: Services not properly initialized. Please authenticate first.")],
                    isError=True
                )
            
            # Mark emails as read using Gmail service
            try:
                results = await self._mark_emails_read_via_service(valid_email_ids, mark_thread)
                
                if not results:
                    return CallToolResult(
                        content=[TextContent(type="text", text="❌ Failed to mark emails as read")],
                        isError=True
                    )
                
                successful_ids = results.get('successful', [])
                failed_ids = results.get('failed', [])
                
                # Format the response
                response_text = f"📧 **Mark Emails Read Results**\n\n"
                
                if successful_ids:
                    response_text += f"✅ **Successfully marked {len(successful_ids)} email(s) as read:**\n"
                    for email_id in successful_ids:
                        response_text += f"   • `{email_id}`\n"
                    
                    if mark_thread:
                        response_text += f"\n🧵 **Thread Mode:** Entire email threads were marked as read\n"
                    else:
                        response_text += f"\n📄 **Individual Mode:** Only specific emails were marked as read\n"
                
                if failed_ids:
                    response_text += f"\n❌ **Failed to mark {len(failed_ids)} email(s) as read:**\n"
                    for fail_info in failed_ids:
                        if isinstance(fail_info, dict):
                            email_id = fail_info.get('email_id', 'Unknown')
                            error = fail_info.get('error', 'Unknown error')
                            response_text += f"   • `{email_id}`: {error}\n"
                        else:
                            response_text += f"   • `{fail_info}`: Processing error\n"
                
                # Summary
                total_processed = len(successful_ids) + len(failed_ids)
                response_text += f"\n📊 **Summary:**\n"
                response_text += f"   • Total processed: {total_processed}\n"
                response_text += f"   • Successful: {len(successful_ids)}\n"
                response_text += f"   • Failed: {len(failed_ids)}\n"
                
                # Add helpful tips
                response_text += f"\n💡 **Tips:**\n"
                response_text += f"• Use `get_email_details` to verify the read status\n"
                response_text += f"• Use `search_emails` with `is:read` to find read emails\n"
                response_text += f"• Failed emails might be already read, deleted, or invalid IDs\n"
                
                if mark_thread:
                    response_text += f"• Thread mode affects all emails in the conversation\n"
                
                logger.info(f"Successfully processed {len(successful_ids)} emails, {len(failed_ids)} failed")
                
                # Return as error if some failed, but include success info
                is_error = len(failed_ids) > 0 and len(successful_ids) == 0
                
                return CallToolResult(
                    content=[TextContent(type="text", text=response_text)],
                    isError=is_error
                )
                
            except Exception as gmail_error:
                error_msg = f"Error marking emails as read via Gmail: {str(gmail_error)}"
                logger.error(f"Gmail service error: {gmail_error}", exc_info=True)
                return CallToolResult(
                    content=[TextContent(type="text", text=f"❌ {error_msg}")],
                    isError=True
                )
                
        except Exception as e:
            logger.error(f"Error in mark_emails_read: {e}", exc_info=True)
            return CallToolResult(
                content=[TextContent(type="text", text=f"❌ Error: {str(e)}")],
                isError=True
            )
    
    async def _mark_emails_read_via_service(self, email_ids: List[str], mark_thread: bool) -> Optional[Dict[str, Any]]:
        """Mark emails as read using the Gmail service."""
        try:
            successful = []
            failed = []
            
            # Use the existing Gmail service method if available
            if hasattr(self.gmail_service, 'mark_emails_read'):
                result = self.gmail_service.mark_emails_read(email_ids, mark_thread)
                if result:
                    return result
            
            # If the Gmail service doesn't have the method, use the raw API
            service = self.gmail_service.service
            
            for email_id in email_ids:
                try:
                    if mark_thread:
                        # Get the thread ID first
                        message = service.users().messages().get(
                            userId='me',
                            id=email_id,
                            format='minimal'
                        ).execute()
                        
                        thread_id = message.get('threadId')
                        if thread_id:
                            # Mark entire thread as read
                            service.users().threads().modify(
                                userId='me',
                                id=thread_id,
                                body={'removeLabelIds': ['UNREAD']}
                            ).execute()
                        else:
                            # Fallback to individual email
                            service.users().messages().modify(
                                userId='me',
                                id=email_id,
                                body={'removeLabelIds': ['UNREAD']}
                            ).execute()
                    else:
                        # Mark individual email as read
                        service.users().messages().modify(
                            userId='me',
                            id=email_id,
                            body={'removeLabelIds': ['UNREAD']}
                        ).execute()
                    
                    successful.append(email_id)
                    logger.info(f"Successfully marked email {email_id} as read")
                    
                except Exception as email_error:
                    error_detail = str(email_error)
                    failed.append({
                        'email_id': email_id,
                        'error': error_detail
                    })
                    logger.warning(f"Failed to mark email {email_id} as read: {error_detail}")
            
            return {
                'successful': successful,
                'failed': failed
            }
            
        except Exception as e:
            logger.error(f"Error marking emails as read via service: {e}")
            return None
    
    def _check_services(self) -> bool:
        """Check if all required services are initialized."""
        return all([
            self.auth_service is not None,
            self.gmail_service is not None,
            self.calendar_service is not None,
            self.auth_service.is_authenticated() if self.auth_service else False
        ])
    
    async def initialize_services(self):
        """Initialize Gmail and Calendar services."""
        try:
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
            
            # Load configuration
            self.config = load_config()
            
            # Initialize authentication service
            self.auth_service = AuthService(
                credentials_path="config/credentials.json", 
                token_path="config/token.json"
            )
            
            # Check authentication status
            if not self.auth_service.is_authenticated():
                logger.error("Not authenticated! Please run the demo frontend first to authenticate.")
                
                # Check alternative token locations
                demo_token_path = os.path.join(os.path.dirname(__file__), "..", "demo_frontend", "config", "token.json")
                if os.path.exists(demo_token_path):
                    logger.info(f"Found token in demo frontend: {demo_token_path}")
                    # Try to use this token
                    self.auth_service = AuthService(
                        credentials_path="config/credentials.json", 
                        token_path=demo_token_path
                    )
                
                if not self.auth_service.is_authenticated():
                    return False
            
            # Initialize services
            credentials = self.auth_service.get_credentials()
            self.gmail_service = GmailService(credentials)
            self.calendar_service = CalendarService(credentials)
            
            logger.info("All services initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize services: {e}")
            return False
    
    async def run(self):
        """Run the MCP server."""
        logger.info("Starting Gmail MCP Server...")
        
        # Initialize services
        if not await self.initialize_services():
            logger.error("Failed to initialize services. Exiting.")
            return False
        
        logger.info("Services initialized. Starting MCP server with stdio transport...")
        
        # Run the MCP server with stdio transport
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="gmail-mcp-server",
                    server_version="1.0.0",
                    capabilities={}
                )
            )

async def main():
    """Main entry point."""
    try:
        server = GmailMCPServer()
        await server.run()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
