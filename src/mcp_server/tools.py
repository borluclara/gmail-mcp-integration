"""MCP Tools for Gmail integration."""

from typing import Dict, Any, List
from mcp.types import Tool

def get_mcp_tools() -> List[Tool]:
    """Get list of MCP tools for Gmail integration."""
    return [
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
            name="summarize_unread_emails",
            description="Get a summary of all unread emails in the inbox",
            inputSchema={
                "type": "object",
                "properties": {
                    "max_emails": {
                        "type": "integer",
                        "description": "Maximum number of emails to summarize (default: 20)",
                        "default": 20
                    }
                }
            }
        ),
        Tool(
            name="draft_email_response",
            description="Draft a response to an email based on its content",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_id": {
                        "type": "string",
                        "description": "ID of the email to respond to"
                    },
                    "response_type": {
                        "type": "string",
                        "enum": ["accept", "decline", "question", "acknowledge", "custom"],
                        "description": "Type of response to draft"
                    },
                    "custom_instruction": {
                        "type": "string",
                        "description": "Custom instruction for response (required if response_type is 'custom')"
                    }
                },
                "required": ["email_id", "response_type"]
            }
        ),
        Tool(
            name="get_email_details",
            description="Get detailed information about a specific email",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_id": {
                        "type": "string",
                        "description": "ID of the email to retrieve"
                    }
                },
                "required": ["email_id"]
            }
        ),
        Tool(
            name="send_email",
            description="Send an email",
            inputSchema={
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "Recipient email address"
                    },
                    "subject": {
                        "type": "string",
                        "description": "Email subject"
                    },
                    "body": {
                        "type": "string",
                        "description": "Email body"
                    },
                    "thread_id": {
                        "type": "string",
                        "description": "Thread ID for reply (optional)"
                    }
                },
                "required": ["to", "subject", "body"]
            }
        ),
        Tool(
            name="list_upcoming_meetings",
            description="List upcoming calendar meetings",
            inputSchema={
                "type": "object",
                "properties": {
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of meetings to return (default: 10)",
                        "default": 10
                    }
                }
            }
        ),
        Tool(
            name="search_emails",
            description="Search emails with a query",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (Gmail search syntax)"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 10)",
                        "default": 10
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="mark_emails_read",
            description="Mark emails as read",
            inputSchema={
                "type": "object",
                "properties": {
                    "email_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of email IDs to mark as read"
                    }
                },
                "required": ["email_ids"]
            }
        ),
        Tool(
            name="hybrid_voice_schedule_meeting",
            description="Schedule a meeting using hybrid input: pre-filled email addresses with voice command for meeting details",
            inputSchema={
                "type": "object",
                "properties": {
                    "emails": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of participant email addresses"
                    },
                    "voice_text": {
                        "type": "string",
                        "description": "Transcribed voice command containing meeting details (time, date, topic)"
                    }
                },
                "required": ["emails", "voice_text"]
            }
        )
    ]
