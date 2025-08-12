"""Helper functions for Gmail MCP integration."""

import re
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import dateutil.parser
import logging
import os
from anthropic import Anthropic
import pytz
import threading
import json

logger = logging.getLogger(__name__)

# Initialize Anthropic client
anthropic_client = None
try:
    anthropic_api_key = os.getenv('ANTHROPIC_API_KEY', '')
    if anthropic_api_key:
        anthropic_client = Anthropic(api_key=anthropic_api_key)
        logger.info("Anthropic client initialized successfully")
    else:
        logger.warning("ANTHROPIC_API_KEY not found - AI features will be limited")
except Exception as e:
    logger.error(f"Failed to initialize Anthropic client: {e}")
    anthropic_client = None

def process_hybrid_meeting_request(voice_text: str, emails: List[str]) -> Dict[str, Any]:
    """
    Process a hybrid meeting request with pre-filled emails and voice command.
    
    Args:
        voice_text: The transcribed voice command
        emails: List of participant emails
        
    Returns:
        Dictionary with success status and meeting details
    """
    try:
        logger.info(f"Processing hybrid meeting request with {len(emails)} emails and voice: {voice_text}")
        
        # Extract time information
        time_patterns = [
            # Pattern for "3:30 pm", "3:30pm"
            r'\b(\d{1,2}):(\d{2})\s*(am|pm)\b',
            r'\b(\d{1,2}):(\d{2})(am|pm)\b',
            # Pattern for "3 pm", "3pm"
            r'\b(\d{1,2})\s+(am|pm)\b',
            r'\b(\d{1,2})(am|pm)\b',
            # Pattern for "3:30"
            r'\b(\d{1,2}):(\d{2})\b',
            # Pattern for just a number (hour)
            r'\b(\d{1,2})\b'
        ]
        
        time_match = None
        for pattern in time_patterns:
            time_match = re.search(pattern, voice_text.lower())
            if time_match:
                logger.info(f"Matched time pattern: {pattern} with groups: {time_match.groups()}")
                break
        
        # Extract date information
        date_patterns = [
            r'\b(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'next\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',
            r'\b(\d{1,2})-(\d{1,2})-(\d{4})\b',
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})\b'
        ]
        
        date_match = None
        for pattern in date_patterns:
            date_match = re.search(pattern, voice_text.lower())
            if date_match:
                break
        
        # Extract duration
        duration_pattern = r'\b(\d+)\s*(hour|hours|hr|hrs|minute|minutes|min|mins)\b'
        duration_match = re.search(duration_pattern, voice_text.lower())
        
        duration = 60  # Default 1 hour
        if duration_match:
            num = int(duration_match.group(1))
            unit = duration_match.group(2)
            if 'hour' in unit or 'hr' in unit:
                duration = num * 60
            elif 'minute' in unit or 'min' in unit:
                duration = num
        
        # Extract subject/title
        subject_patterns = [
            r'\babout\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\bfor\s+(.+?)(?:\s+at|\s+on|\s+about|\s+with|$)',
            r'\bregarding\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\btopic\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\bto discuss\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)'
        ]
        
        subject = "Meeting"
        for pattern in subject_patterns:
            subject_match = re.search(pattern, voice_text.lower())
            if subject_match:
                subject = subject_match.group(1).strip()
                break
                
        # Parse time and date
        now = datetime.now(pytz.UTC)
        meeting_datetime = now
        
        # Handle date
        if date_match:
            date_str = date_match.group(1) if date_match.group(1) else date_match.group(0)
            
            if 'next' in date_match.group(0):
                # Handle "next Monday", etc.
                day_name = date_str.lower()
                if day_name in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                    days_ahead = _get_days_ahead(day_name) + 7  # Add a week
                    meeting_datetime = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() == 'today':
                meeting_datetime = now.replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() == 'tomorrow':
                meeting_datetime = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                # Find next occurrence of the day
                days_ahead = _get_days_ahead(date_str.lower())
                meeting_datetime = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Handle time
        if time_match:
            hour = int(time_match.group(1))
            
            # Handle minute value - check if it's actually a minute value and not 'am'/'pm'
            minute = 0
            if len(time_match.groups()) > 1 and time_match.group(2):
                if time_match.group(2).isdigit():
                    minute = int(time_match.group(2))
            
            # Handle AM/PM - careful to check which group it might be in
            am_pm = None
            for group in time_match.groups():
                if group and group.lower() in ['am', 'pm']:
                    am_pm = group.lower()
                    break
                    
            if am_pm:
                if am_pm == 'pm' and hour != 12:
                    hour += 12
                elif am_pm == 'am' and hour == 12:
                    hour = 0
            elif hour < 8:
                # Default assumption: times < 8 without AM/PM specified are PM
                hour += 12
            
            logger.info(f"Setting meeting time to {hour}:{minute:02d}")
            meeting_datetime = meeting_datetime.replace(hour=hour, minute=minute)
        else:
            # Default to 2 PM if no time specified
            logger.info("No time specified, defaulting to 2:00 PM")
            meeting_datetime = meeting_datetime.replace(hour=14, minute=0)
        
        # Format time for display
        time_str = meeting_datetime.strftime("%A, %B %d at %I:%M %p")
        
        # Format participant emails
        emails_str = ", ".join(emails)
        
        # Create meeting details
        meeting_details = {
            'title': subject.title(),
            'participants': emails,
            'start_datetime': meeting_datetime,
            'duration': duration,
            'description': f"Meeting scheduled via hybrid voice command: {voice_text}",
            'location': ''
        }
        
        # Create meeting summary for display
        meeting_summary = {
            "title": subject.title(),
            "participants": emails_str,
            "time": time_str,
            "duration": f"{duration} minutes"
        }
        
        return {
            "success": True,
            "text": voice_text,
            "meeting_details": meeting_details,
            "meeting_summary": meeting_summary,
            "message": "Meeting details extracted successfully"
        }
        
    except Exception as e:
        logger.error(f"Error in hybrid meeting request processing: {e}")
        return {
            "success": False,
            "error": f"Error processing meeting details: {str(e)}",
            "text": voice_text
        }

def parse_meeting_request(request: str) -> Optional[Dict[str, Any]]:
    """Parse natural language meeting request into structured data."""
    try:
        logger.info(f"Parsing meeting request: {request}")
        
        # Try to extract contacts (names or emails)
        try:
            from utils.contacts import extract_contacts_from_text
            emails = extract_contacts_from_text(request)
        except ImportError:
            # Fallback to just email extraction if contacts module not available
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, request)
        
        logger.info(f"Extracted participants: {emails}")
        
        if not emails:
            logger.warning("No participants (email addresses or contacts) found in the request")
            return None
        
        # Extract time information
        time_patterns = [
            # Pattern for "3:30 pm", "3:30pm"
            r'\b(\d{1,2}):(\d{2})\s*(am|pm)\b',
            r'\b(\d{1,2}):(\d{2})(am|pm)\b',
            # Pattern for "3 pm", "3pm"
            r'\b(\d{1,2})\s+(am|pm)\b',
            r'\b(\d{1,2})(am|pm)\b',
            # Pattern for "3:30"
            r'\b(\d{1,2}):(\d{2})\b',
            # Pattern for just a number (hour)
            r'\b(\d{1,2})\b'
        ]
        
        time_match = None
        for pattern in time_patterns:
            time_match = re.search(pattern, request.lower())
            if time_match:
                logger.info(f"Matched time pattern: {pattern} with groups: {time_match.groups()}")
                break
        
        # Extract date information
        date_patterns = [
            r'\b(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',
            r'\b(\d{1,2})-(\d{1,2})-(\d{4})\b',
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})\b'
        ]
        
        date_match = None
        for pattern in date_patterns:
            date_match = re.search(pattern, request.lower())
            if date_match:
                break
        
        # Extract duration
        duration_pattern = r'\b(\d+)\s*(hour|hours|hr|hrs|minute|minutes|min|mins)\b'
        duration_match = re.search(duration_pattern, request.lower())
        
        duration = 60  # Default 1 hour
        if duration_match:
            num = int(duration_match.group(1))
            unit = duration_match.group(2)
            if 'hour' in unit or 'hr' in unit:
                duration = num * 60
            elif 'minute' in unit or 'min' in unit:
                duration = num
        
        # Extract subject/title
        subject_patterns = [
            r'\babout\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\bfor\s+(.+?)(?:\s+at|\s+on|\s+about|\s+with|$)',
            r'\bregarding\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\bmeeting\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)'
        ]
        
        subject = "Meeting"
        for pattern in subject_patterns:
            subject_match = re.search(pattern, request.lower())
            if subject_match:
                subject = subject_match.group(1).strip()
                break
        
        # Parse time and date
        now = datetime.now(pytz.UTC)
        meeting_datetime = now
        
        # Handle date
        if date_match:
            date_str = date_match.group(1) if date_match.group(1) else date_match.group(0)
            if date_str.lower() == 'today':
                meeting_datetime = now.replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() == 'tomorrow':
                meeting_datetime = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                # Find next occurrence of the day
                days_ahead = _get_days_ahead(date_str.lower())
                meeting_datetime = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Handle time
        if time_match:
            hour = int(time_match.group(1))
            
            # Handle minute value - check if it's actually a minute value and not 'am'/'pm'
            minute = 0
            if len(time_match.groups()) > 1 and time_match.group(2):
                if time_match.group(2).isdigit():
                    minute = int(time_match.group(2))
            
            # Handle AM/PM
            if len(time_match.groups()) >= 3 and time_match.group(3):
                am_pm = time_match.group(3).lower()
                if am_pm == 'pm' and hour != 12:
                    hour += 12
                elif am_pm == 'am' and hour == 12:
                    hour = 0
            # Also check if group(2) might be 'am' or 'pm'
            elif len(time_match.groups()) > 1 and time_match.group(2):
                if time_match.group(2).lower() in ['am', 'pm']:
                    am_pm = time_match.group(2).lower()
                    if am_pm == 'pm' and hour != 12:
                        hour += 12
                    elif am_pm == 'am' and hour == 12:
                        hour = 0
            
            logger.info(f"Setting meeting time to {hour}:{minute:02d}")
            meeting_datetime = meeting_datetime.replace(hour=hour, minute=minute)
        else:
            # Default to 2 PM if no time specified
            logger.info("No time specified, defaulting to 2:00 PM")
            meeting_datetime = meeting_datetime.replace(hour=14, minute=0)
        
        # Format the datetime properly for ISO format
        # Since the datetime is already timezone-aware (UTC), we can just use isoformat()
        iso_datetime = meeting_datetime.isoformat()
        
        return {
            'title': subject.title(),
            'participants': emails,
            'start_datetime': iso_datetime,
            'duration': duration,
            'description': f"Meeting scheduled via MCP: {request}",
            'location': ''
        }
    
    except Exception as e:
        logger.error(f"Error parsing meeting request: {e}")
        return None

def parse_hybrid_meeting_request(voice_text: str, participants: List[str]) -> Optional[Dict[str, Any]]:
    """
    Parse hybrid meeting request: voice text with pre-provided participants.
    This is specifically for the hybrid voice scheduling where emails are provided separately.
    """
    try:
        logger.info(f"Parsing hybrid meeting request with voice: '{voice_text}' and participants: {participants}")
        
        if not participants:
            logger.warning("No participants provided for hybrid meeting request")
            return None
            
        if not voice_text or voice_text.strip() == "":
            logger.warning("No voice text provided for hybrid meeting request")
            return None
        
        # Clean voice text to remove common speech artifacts first
        cleaned_voice_text = voice_text.lower()
        artifacts = ['candle and', 'cancel and', 'handle and', 'and uh', 'um', 'uh', 'schedule a', 'schedule']
        for artifact in artifacts:
            cleaned_voice_text = cleaned_voice_text.replace(artifact, ' ')
        # Clean up extra spaces
        cleaned_voice_text = ' '.join(cleaned_voice_text.split())
        logger.info(f"Cleaned voice text: '{cleaned_voice_text}'")
        
        # Extract time information with improved patterns for "3:00 p.m." format
        time_patterns = [
            # Pattern for "3:00 p.m." with required space - most specific first
            r'\b(\d{1,2}):(\d{2})\s+p\s*\.\s*m\s*\.?\b',
            r'\b(\d{1,2}):(\d{2})\s+a\s*\.\s*m\s*\.?\b',
            # Pattern for "3:30 pm", "3:30pm"  
            r'\b(\d{1,2}):(\d{2})\s*(pm|am)\b',
            # Pattern for "3 p.m.", "3 pm"
            r'\b(\d{1,2})\s+p\s*\.\s*m\s*\.?\b',
            r'\b(\d{1,2})\s+a\s*\.\s*m\s*\.?\b',
            r'\b(\d{1,2})\s*(pm|am)\b',
            # Pattern for "3:30" without am/pm (AFTER all am/pm patterns)
            r'\b(\d{1,2}):(\d{2})\b',
            # Pattern for just a number (hour)
            r'\b(\d{1,2})\s*(?:o\'?clock)?\b'
        ]
        
        time_match = None
        is_pm = False
        is_am = False
        
        for pattern in time_patterns:
            time_match = re.search(pattern, cleaned_voice_text)
            if time_match:
                logger.info(f"Matched time pattern: {pattern} with groups: {time_match.groups()}")
                # Check if this match contains PM/AM indicators
                match_text = time_match.group(0).lower()
                if 'p.m' in match_text or 'pm' in match_text:
                    is_pm = True
                elif 'a.m' in match_text or 'am' in match_text:
                    is_am = True
                # Also check in the groups themselves for pm/am
                for group in time_match.groups():
                    if group and group.lower() in ['pm', 'am']:
                        if group.lower() == 'pm':
                            is_pm = True
                        else:
                            is_am = True
                        break
                break
        
        # Extract date information
        date_patterns = [
            r'\b(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'next\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',
            r'\b(\d{1,2})-(\d{1,2})-(\d{4})\b',
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})\b'
        ]
        
        date_match = None
        for pattern in date_patterns:
            date_match = re.search(pattern, cleaned_voice_text)
            if date_match:
                logger.info(f"Matched date pattern: {pattern}")
                break
        
        # Extract duration
        duration_pattern = r'\b(\d+)\s*(hour|hours|hr|hrs|minute|minutes|min|mins)\b'
        duration_match = re.search(duration_pattern, cleaned_voice_text)
        
        duration = 60  # Default 1 hour
        if duration_match:
            num = int(duration_match.group(1))
            unit = duration_match.group(2)
            if 'hour' in unit or 'hr' in unit:
                duration = num * 60
            elif 'minute' in unit or 'min' in unit:
                duration = num
        
        # Extract subject/title with better patterns for "about development"
        subject_patterns = [
            r'\babout\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|\s+tomorrow|\s+today|\s+\d|$)',
            r'\bfor\s+(.+?)(?:\s+at|\s+on|\s+about|\s+with|\s+tomorrow|\s+today|\s+\d|$)',
            r'\bregarding\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|\s+tomorrow|\s+today|\s+\d|$)',
            r'\btopic\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|\s+tomorrow|\s+today|\s+\d|$)',
            r'\bto discuss\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|\s+tomorrow|\s+today|\s+\d|$)',
            # More flexible pattern for titles
            r'meeting\s+(.+?)(?:\s+at|\s+on|\s+tomorrow|\s+today|\s+\d|$)'
        ]
        
        subject = "Meeting"
        for pattern in subject_patterns:
            subject_match = re.search(pattern, cleaned_voice_text)
            if subject_match:
                subject = subject_match.group(1).strip()
                logger.info(f"Extracted subject: '{subject}' using pattern: {pattern}")
                break
        
        # If no specific subject found, try to extract any meaningful words after common indicators
        if subject == "Meeting":
            # Look for any words that might be the meeting topic
            topic_words = []
            words = cleaned_voice_text.split()
            
            # Strategy 1: Look for words after 'about', 'for', etc.
            for i, word in enumerate(words):
                if word in ['about', 'for', 'regarding', 'on']:
                    # Take the next few words as potential topic
                    if i + 1 < len(words):
                        remaining_words = words[i+1:]
                        # Stop at time/date words
                        stop_words = ['at', 'on', 'tomorrow', 'today', 'monday', 'tuesday', 'wednesday', 
                                     'thursday', 'friday', 'saturday', 'sunday', 'am', 'pm', 'p.m.', 'a.m.']
                        topic_words = []
                        for remaining_word in remaining_words:
                            if any(stop in remaining_word or remaining_word.startswith(stop) for stop in stop_words):
                                break
                            # Filter out meaningless words
                            if remaining_word not in ['and', 'the', 'a', 'an', 'with', 'to', 'of', 'in']:
                                topic_words.append(remaining_word)
                        if topic_words:  # If we found something, break
                            break
            
            # Strategy 2: If still no topic, look for meaningful words in the middle
            if not topic_words:
                # Look for words that could be meeting topics (excluding time/date/filler words)
                meaningful_words = []
                skip_words = ['meeting', 'tomorrow', 'today', 'at', 'on', 'and', 'the', 'a', 'an', 
                             'with', 'to', 'of', 'in', 'about', 'for', 'am', 'pm', 'p.m.', 'a.m.', 'o\'clock',
                             'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
                
                for word in words:
                    # Skip numbers, time words, and filler words
                    if (word not in skip_words and 
                        not re.match(r'^\d+$', word) and  # Skip pure numbers
                        not re.match(r'^\d+:\d+$', word) and  # Skip time formats
                        len(word) > 2):  # Skip very short words
                        meaningful_words.append(word)
                
                # Take up to 3 meaningful words as the topic
                topic_words = meaningful_words[:3]
            
            if topic_words:
                subject = ' '.join(topic_words).strip()
                logger.info(f"Extracted subject from context: '{subject}'")
            else:
                logger.info("No specific subject found, using default")
                subject = "Meeting"
        
        # Parse time and date
        now = datetime.now(pytz.UTC)
        meeting_datetime = now
        
        # Handle date
        if date_match:
            date_str = date_match.group(1) if date_match.group(1) else date_match.group(0)
            logger.info(f"Processing date: '{date_str}'")
            
            if date_str.lower() == 'today':
                meeting_datetime = now.replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() == 'tomorrow':
                meeting_datetime = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                # Find next occurrence of the day
                days_ahead = _get_days_ahead(date_str.lower())
                if days_ahead == 0:  # Same day, schedule for next week
                    days_ahead = 7
                meeting_datetime = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
        else:
            # Default to tomorrow if no date specified
            logger.info("No date specified, defaulting to tomorrow")
            meeting_datetime = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Handle time
        if time_match:
            groups = time_match.groups()
            logger.info(f"Processing time groups: {groups}")
            
            hour = int(groups[0])
            minute = int(groups[1]) if len(groups) > 1 and groups[1] and groups[1].isdigit() else 0
            
            # Use the PM/AM detection from the pattern matching
            if is_pm:
                if hour != 12:
                    hour += 12
                logger.info(f"Detected PM, converted hour to: {hour}")
            elif is_am:
                if hour == 12:
                    hour = 0
                logger.info(f"Detected AM, converted hour to: {hour}")
            else:
                # If no AM/PM specified, assume PM for reasonable meeting hours
                if hour < 8:  # If hour is very early, assume PM
                    hour += 12
                    logger.info(f"No AM/PM specified, assuming PM for hour {hour-12}, converted to: {hour}")
                elif hour >= 8 and hour < 12:
                    logger.info(f"No AM/PM specified, keeping hour {hour} as AM")
                # hour 12 stays as is
            
            logger.info(f"Final time: {hour}:{minute:02d}")
            meeting_datetime = meeting_datetime.replace(hour=hour, minute=minute)
        else:
            # Default to 2 PM if no time specified
            logger.info("No time specified, defaulting to 2:00 PM")
            meeting_datetime = meeting_datetime.replace(hour=14, minute=0)
        
        # Format the datetime properly for ISO format
        iso_datetime = meeting_datetime.isoformat()
        
        result = {
            'title': subject.title(),
            'participants': participants,  # Use the provided participants
            'start_datetime': iso_datetime,
            'duration': duration,
            'description': f"Meeting scheduled via hybrid voice command: {voice_text}",
            'location': ''
        }
        
        logger.info(f"Successfully parsed hybrid meeting request: {result}")
        return result
    
    except Exception as e:
        logger.error(f"Error parsing hybrid meeting request: {e}")
        return None

def _get_days_ahead(day_name: str) -> int:
    """Get number of days ahead for a given day name."""
    days = {
        'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
        'friday': 4, 'saturday': 5, 'sunday': 6
    }
    
    today = datetime.now(pytz.UTC).weekday()
    target_day = days[day_name]
    
    if target_day > today:
        return target_day - today
    else:
        return 7 - today + target_day

def generate_email_summary(emails: List[Dict[str, Any]]) -> str:
    """Generate an AI-powered summary of unread emails."""
    if not emails:
        return "No unread emails found."
    
    # Use AI for intelligent summary if available
    if anthropic_client and len(emails) > 0:
        return _generate_ai_email_summary(emails)
    else:
        return _generate_template_email_summary(emails)

def _generate_ai_email_summary(emails: List[Dict[str, Any]]) -> str:
    """Generate AI-powered email summary using Anthropic Claude."""
    try:
        # Prepare email data for AI analysis
        email_data = []
        for i, email in enumerate(emails[:20]):  # Limit to first 20 emails
            email_info = {
                'number': i + 1,
                'from': email.get('from', 'Unknown'),
                'subject': email.get('subject', 'No Subject'),
                'snippet': email.get('snippet', ''),
                'date': email.get('date', '')
            }
            email_data.append(email_info)
        
        # Create the AI prompt
        prompt = f"""Please analyze these {len(emails)} unread emails and provide a comprehensive summary.

Email Data:
{chr(10).join([f"{i+1}. FROM: {email['from']} | SUBJECT: {email['subject']} | SNIPPET: {email['snippet']}" for i, email in enumerate(email_data)])}

Please provide a summary that includes:
1. Total number of emails
2. Key themes or categories (meetings, urgent items, requests, etc.)
3. Most important/urgent emails that need immediate attention
4. Brief overview of what each sender is about
5. Any deadlines or time-sensitive items mentioned

Format the response with emojis and bullet points for readability. Be concise but informative."""

        # Call Anthropic API
        response = anthropic_client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=800,
            temperature=0.5,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.content[0].text.strip()
        
    except Exception as e:
        logger.error(f"AI email summary generation failed: {e}")
        return _generate_template_email_summary(emails)

def _generate_template_email_summary(emails: List[Dict[str, Any]]) -> str:
    """Generate template-based email summary as fallback."""
    summary = f"📧 **Email Summary** - {len(emails)} unread emails\n\n"
    
    # Group emails by sender
    sender_groups = {}
    for email in emails:
        sender = email.get('from', 'Unknown')
        # Extract name from email format "Name <email@domain.com>"
        name_match = re.match(r'([^<]+)<([^>]+)>', sender)
        if name_match:
            sender = name_match.group(1).strip()
        
        if sender not in sender_groups:
            sender_groups[sender] = []
        sender_groups[sender].append(email)
    
    # Generate summary by sender
    for sender, sender_emails in sender_groups.items():
        summary += f"**From: {sender}** ({len(sender_emails)} emails)\n"
        
        for email in sender_emails[:3]:  # Show first 3 emails per sender
            subject = email.get('subject', 'No Subject')
            snippet = email.get('snippet', '')
            
            # Truncate long subjects and snippets
            if len(subject) > 50:
                subject = subject[:47] + "..."
            if len(snippet) > 100:
                snippet = snippet[:97] + "..."
            
            summary += f"  • {subject}\n"
            if snippet:
                summary += f"    {snippet}\n"
        
        if len(sender_emails) > 3:
            summary += f"  ... and {len(sender_emails) - 3} more emails\n"
        
        summary += "\n"
    
    # Add priority indicators
    urgent_keywords = ['urgent', 'asap', 'important', 'priority', 'deadline']
    urgent_emails = []
    
    for email in emails:
        subject = email.get('subject', '').lower()
        body = email.get('body', '').lower()
        
        if any(keyword in subject or keyword in body for keyword in urgent_keywords):
            urgent_emails.append(email)
    
    if urgent_emails:
        summary += f"⚠️ **Urgent/Important emails:** {len(urgent_emails)}\n"
        for email in urgent_emails[:3]:
            summary += f"  • {email.get('subject', 'No Subject')} - {email.get('from', 'Unknown')}\n"
        summary += "\n"
    
    # Add meeting requests
    meeting_keywords = ['meeting', 'calendar', 'schedule', 'appointment', 'call']
    meeting_emails = []
    
    for email in emails:
        subject = email.get('subject', '').lower()
        body = email.get('body', '').lower()
        
        if any(keyword in subject or keyword in body for keyword in meeting_keywords):
            meeting_emails.append(email)
    
    if meeting_emails:
        summary += f"📅 **Meeting/Calendar related:** {len(meeting_emails)}\n"
        for email in meeting_emails[:3]:
            summary += f"  • {email.get('subject', 'No Subject')} - {email.get('from', 'Unknown')}\n"
        summary += "\n"
    
    return summary

def draft_email_response(email: Dict[str, Any], response_type: str, custom_instruction: str = "") -> Dict[str, str]:
    """Draft an AI-powered email response based on the original email and response type."""
    original_subject = email.get('subject', '')
    original_from = email.get('from', '')
    original_body = email.get('body', '')
    
    # Create subject line
    if original_subject.lower().startswith('re:'):
        subject = original_subject
    else:
        subject = f"Re: {original_subject}"
    
    # Generate AI-powered response body
    if anthropic_client:
        body = _generate_ai_response(original_body, original_subject, original_from, response_type, custom_instruction)
    else:
        # Fallback to template responses if AI is not available
        body = _generate_template_response(original_body, response_type, custom_instruction)
    
    # Remove any existing signatures that might have been generated by AI
    body = remove_existing_signature(body)
    
    # Get user's name from Google account
    user_name = _get_user_name()
    logger.info(f"Retrieved user name for signature: '{user_name}'")
    
    # Add single signature with user's name
    body += f"\n\nBest regards,\n{user_name}"
    
    return {
        'subject': subject,
        'body': body,
        'to': original_from
    }

def extract_sender_name(email_address: str) -> str:
    """Extract the sender's name from email address."""
    if not email_address:
        return "there"
    
    # Handle format: "Name <email@domain.com>"
    name_match = re.match(r'([^<]+)<([^>]+)>', email_address)
    if name_match:
        name = name_match.group(1).strip()
        # Remove any quotes
        name = name.strip('"\'')
        return name if name else "there"
    
    # Handle format: "email@domain.com"
    # Extract name from email username
    email_only = email_address.strip()
    if '@' in email_only:
        username = email_only.split('@')[0]
        # Convert common patterns to readable names
        username = username.replace('.', ' ').replace('_', ' ').replace('-', ' ')
        # Title case the name
        return username.title() if username else "there"
    
    return "there"

def _generate_ai_response(original_body: str, original_subject: str, original_sender: str, response_type: str, custom_instruction: str) -> str:
    """Generate AI-powered email response using Anthropic Claude."""
    try:
        # Clean the original email body
        cleaned_body = clean_email_body(original_body)
        
        # Extract sender name from email address
        sender_name = extract_sender_name(original_sender)
        
        # Handle very simple greetings with quick responses
        if response_type == "smart":
            simple_response = _handle_simple_greetings(cleaned_body, sender_name)
            if simple_response:
                return simple_response
        
        # Create the prompt based on response type
        if response_type == "smart":
            response_instruction = "Analyze the email content and tone, then write the most appropriate response. Handle greetings, requests, questions, meeting invitations, or any other content intelligently."
        elif response_type == "accept":
            response_instruction = "Write a professional and friendly acceptance response."
        elif response_type == "decline":
            response_instruction = "Write a polite and professional decline response."
        elif response_type == "question":
            response_instruction = "Write a response that asks relevant clarifying questions."
        elif response_type == "acknowledge":
            response_instruction = "Write a professional acknowledgment response."
        elif response_type == "custom":
            response_instruction = f"Write a response following this instruction: {custom_instruction}"
        else:
            response_instruction = "Write an appropriate professional response."
        
        # Create the AI prompt
        prompt = f"""You are writing an email response. The sender's name is "{sender_name}".

**Original Email Subject:** {original_subject}

**Original Email Content:**
{cleaned_body}

**Response Instructions:** {response_instruction}

**IMPORTANT RULES:**
1. **Greeting**: Start with "Hi {sender_name}" or "Hello {sender_name}" (use the sender's name, not your own)
2. **Simple responses for simple emails**:
   - If it's just "How are you?" → "I'm doing well, thank you! How about you?"
   - If it's just "Good morning" → "Good morning! I hope you're having a great day."
   - If it's just "How's it going?" → "Things are going well, thanks for asking! How are things with you?"
3. **Keep it natural and conversational** for casual emails
4. **Don't over-complicate simple greetings** - match the tone and length
5. **For business emails**, be more formal and detailed
6. **NEVER INCLUDE ANY SIGNATURE, CLOSING, OR SIGN-OFF** - Do NOT write "Best regards", "Sincerely", "Thanks", "Cheers", or ANY closing phrase. Do NOT write your name or "[Your Name]". The signature will be added automatically later.
7. **Be concise** - if the original email is short and casual, keep your response short and casual
8. **End your response with the main content** - do not add any closing phrases, names, or signatures

**Email Analysis:**
- Is this a simple greeting/casual check-in? If yes, keep the response short and friendly
- Is this a business inquiry? If yes, be more formal and detailed
- Is this a meeting request? If yes, acknowledge and ask for details
- Is this a question that needs a detailed answer? If yes, provide helpful information

Write only the email body content, no subject line or signature."""

        # Call Anthropic API
        response = anthropic_client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=300,  # Reduced for more concise responses
            temperature=0.5,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.content[0].text.strip()
        
    except Exception as e:
        logger.error(f"AI response generation failed: {e}")
        return _generate_template_response(original_body, response_type, custom_instruction)

def _handle_simple_greetings(email_body: str, sender_name: str) -> Optional[str]:
    """Handle very simple greetings with quick, natural responses."""
    # Normalize the email body
    normalized = email_body.lower().strip()
    
    # Remove common greetings and punctuation for pattern matching
    clean_body = re.sub(r'^(hi|hello|hey)[,\s]*', '', normalized)
    clean_body = clean_body.strip('.!?')
    
    # Simple greeting patterns
    greeting_patterns = {
        # How are you variations
        r'.*(how are you|how\'re you|how are you doing|how\'s it going|how are things|how is everything).*': 
            f"Hi {sender_name}! I'm doing well, thank you! How about you?",
        
        # Good morning/afternoon/evening (can be anywhere in short message)
        r'^(good morning|good afternoon|good evening|morning|afternoon|evening).*$':
            f"Good morning {sender_name}! I hope you're having a great day.",
        
        # Just checking in
        r'.*(just checking in|checking in|hope you\'re well|hope all is well).*':
            f"Hi {sender_name}! Thanks for checking in. I'm doing well, I hope you are too!",
        
        # What's up variations
        r'.*(what\'s up|whats up|sup|what\'s new|whats new).*':
            f"Hi {sender_name}! Not much, just keeping busy. What's new with you?",
        
        # Hope you're doing well
        r'.*(hope you\'re doing well|hope you are doing well|hope you\'re well).*':
            f"Hi {sender_name}! Thanks for the kind words. I'm doing well, and I hope you are too!",
    }
    
    # Check if it's a simple greeting
    for pattern, response in greeting_patterns.items():
        if re.match(pattern, clean_body):
            return response
    
    # Special case for very short messages with greeting words
    if len(email_body) < 30:
        if any(word in normalized for word in ['how', 'doing', 'good', 'morning', 'afternoon', 'well']):
            return f"Hi {sender_name}! I'm doing well, thank you! How about you?"
        elif any(word in normalized for word in ['morning', 'afternoon', 'evening']):
            return f"Good morning {sender_name}! I hope you're having a great day."
    
    return None

def _generate_template_response(original_body: str, response_type: str, custom_instruction: str) -> str:
    """Generate template-based response as fallback."""
    if response_type == "accept":
        return _generate_accept_response(original_body)
    elif response_type == "decline":
        return _generate_decline_response(original_body)
    elif response_type == "question":
        return _generate_question_response(original_body)
    elif response_type == "acknowledge":
        return _generate_acknowledge_response(original_body)
    elif response_type == "custom":
        return _generate_custom_response(original_body, custom_instruction)
    else:
        return _generate_generic_response(original_body)

def _generate_accept_response(original_body: str) -> str:
    """Generate an acceptance response."""
    return "Thank you for your email.\n\nI would be happy to accept your request/invitation. Please let me know if you need any additional information from me.\n\nLooking forward to hearing from you."

def _generate_decline_response(original_body: str) -> str:
    """Generate a decline response."""
    return "Thank you for your email.\n\nUnfortunately, I won't be able to accommodate your request at this time. I apologize for any inconvenience this may cause.\n\nPlease let me know if there's anything else I can help you with."

def _generate_question_response(original_body: str) -> str:
    """Generate a response with questions."""
    return "Thank you for your email.\n\nI have a few questions to better understand your request:\n\n1. Could you provide more details about [specific aspect]?\n2. What would be the preferred timeline for this?\n3. Are there any specific requirements I should be aware of?\n\nI look forward to your response."

def _generate_acknowledge_response(original_body: str) -> str:
    """Generate an acknowledgment response."""
    return "Thank you for your email.\n\nI have received your message and will review it carefully. I'll get back to you with a detailed response soon.\n\nIf you have any urgent concerns, please don't hesitate to reach out."

def _generate_custom_response(original_body: str, instruction: str) -> str:
    """Generate a custom response based on instruction."""
    return f"Thank you for your email.\n\n{instruction}\n\nPlease let me know if you need any clarification or have additional questions."

def _generate_generic_response(original_body: str) -> str:
    """Generate a generic response."""
    return "Thank you for your email.\n\nI have received your message and will respond appropriately. Please let me know if you need anything else in the meantime."

def extract_email_addresses(text: str) -> List[str]:
    """Extract email addresses from text."""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)

def format_datetime(dt_string: str) -> str:
    """Format datetime string for display."""
    try:
        dt = dateutil.parser.parse(dt_string)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return dt_string

def clean_email_body(body: str) -> str:
    """Clean email body by removing excessive whitespace and formatting for AI analysis."""
    if not body:
        return ""
    
    # Remove excessive whitespace
    body = re.sub(r'\n\s*\n', '\n\n', body)
    body = re.sub(r'\s+', ' ', body)
    
    # Remove email signatures (common patterns)
    body = re.sub(r'\n\s*--\s*\n.*', '', body, flags=re.DOTALL)
    body = re.sub(r'\n\s*Sent from my.*', '', body, flags=re.DOTALL)
    body = re.sub(r'\n\s*Get Outlook for.*', '', body, flags=re.DOTALL)
    
    # Remove quoted text (replied emails)
    body = re.sub(r'\n\s*>.*', '', body, flags=re.MULTILINE)
    body = re.sub(r'\n\s*On.*wrote:.*', '', body, flags=re.DOTALL)
    
    # Remove HTML tags if present
    body = re.sub(r'<[^>]+>', '', body)
    
    # Remove email headers and metadata
    body = re.sub(r'From:.*?\n', '', body, flags=re.IGNORECASE)
    body = re.sub(r'To:.*?\n', '', body, flags=re.IGNORECASE)
    body = re.sub(r'Subject:.*?\n', '', body, flags=re.IGNORECASE)
    body = re.sub(r'Date:.*?\n', '', body, flags=re.IGNORECASE)
    
    # Remove excessive line breaks
    body = re.sub(r'\n{3,}', '\n\n', body)
    
    return body.strip()

def validate_email_address(email: str) -> bool:
    """Validate email address format."""
    pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'
    return re.match(pattern, email) is not None

def parse_meeting_request_with_contacts(voice_text: str) -> Dict[str, Any]:
    """
    Enhanced meeting request parser that prioritizes contact lookup.
    Returns a result dictionary with success/error status and meeting details.
    """
    try:
        from utils.contacts import extract_contacts_from_text
        
        # Extract contacts (will lookup names and convert to emails)
        emails = extract_contacts_from_text(voice_text)
        
        if not emails:
            logger.warning("No participants (contacts or email addresses) found in the request")
            return {
                "success": False,
                "error": "No participants found. Please mention contact names or email addresses."
            }
        
        # Process the rest of the meeting details using similar logic to parse_meeting_request
        # Extract time information
        time_patterns = [
            # Pattern for "3:30 pm", "3:30pm"
            r'\b(\d{1,2}):(\d{2})\s*(am|pm)\b',
            r'\b(\d{1,2}):(\d{2})(am|pm)\b',
            # Pattern for "3 pm", "3pm"
            r'\b(\d{1,2})\s+(am|pm)\b',
            r'\b(\d{1,2})(am|pm)\b',
            # Pattern for "3:30"
            r'\b(\d{1,2}):(\d{2})\b',
            # Pattern for just a number (hour)
            r'\b(\d{1,2})\b'
        ]
        
        time_match = None
        for pattern in time_patterns:
            time_match = re.search(pattern, voice_text.lower())
            if time_match:
                logger.info(f"Matched time pattern: {pattern} with groups: {time_match.groups()}")
                break
        
        # Extract date information
        date_patterns = [
            r'\b(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'next\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',
            r'\b(\d{1,2})-(\d{1,2})-(\d{4})\b',
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})\b'
        ]
        
        date_match = None
        for pattern in date_patterns:
            date_match = re.search(pattern, voice_text.lower())
            if date_match:
                break
        
        # Extract duration
        duration_pattern = r'\b(\d+)\s*(hour|hours|hr|hrs|minute|minutes|min|mins)\b'
        duration_match = re.search(duration_pattern, voice_text.lower())
        
        duration = 60  # Default 1 hour
        if duration_match:
            num = int(duration_match.group(1))
            unit = duration_match.group(2)
            if 'hour' in unit or 'hr' in unit:
                duration = num * 60
            elif 'minute' in unit or 'min' in unit:
                duration = num
        
        # Extract subject/title
        subject_patterns = [
            r'\babout\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\bfor\s+(.+?)(?:\s+at|\s+on|\s+about|\s+with|$)',
            r'\bregarding\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\btopic\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)',
            r'\bto discuss\s+(.+?)(?:\s+at|\s+on|\s+for|\s+with|$)'
        ]
        
        subject = "Meeting"
        for pattern in subject_patterns:
            subject_match = re.search(pattern, voice_text.lower())
            if subject_match:
                subject = subject_match.group(1).strip()
                break
        
        # If no specific topic found, use a general title with the first contact name
        if subject == "Meeting" and emails:
            from utils.contacts import load_contacts
            contacts = load_contacts()
            contact_names = [name for name, email in contacts.items() if email in emails]
            if contact_names:
                if len(contact_names) == 1:
                    subject = f"Meeting with {contact_names[0].title()}"
                else:
                    subject = f"Meeting with {', '.join(contact_names[:-1]).title()} and {contact_names[-1].title()}"
        
        # Parse time and date
        now = datetime.now(pytz.UTC)
        meeting_datetime = now
        
        # Handle date
        if date_match:
            date_str = date_match.group(1) if date_match.group(1) else date_match.group(0)
            
            if 'next' in date_match.group(0):
                # Handle "next Monday", etc.
                day_name = date_match.group(1)
                days_ahead = _get_days_ahead(day_name) + 7  # Add a week
                meeting_datetime = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() == 'today':
                meeting_datetime = now.replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() == 'tomorrow':
                meeting_datetime = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_str.lower() in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                # Find next occurrence of the day
                days_ahead = _get_days_ahead(date_str.lower())
                meeting_datetime = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Handle time
        if time_match:
            hour = int(time_match.group(1))
            
            # Handle minute value - check if it's actually a minute value and not 'am'/'pm'
            minute = 0
            if len(time_match.groups()) > 1 and time_match.group(2):
                if time_match.group(2).isdigit():
                    minute = int(time_match.group(2))
            
            # Handle AM/PM - careful to check which group it might be in
            am_pm = None
            for group in time_match.groups():
                if group and group.lower() in ['am', 'pm']:
                    am_pm = group.lower()
                    break
                    
            if am_pm:
                if am_pm == 'pm' and hour != 12:
                    hour += 12
                elif am_pm == 'am' and hour == 12:
                    hour = 0
            elif hour < 8:
                # Default assumption: times < 8 without AM/PM specified are PM
                hour += 12
            
            logger.info(f"Setting meeting time to {hour}:{minute:02d}")
            meeting_datetime = meeting_datetime.replace(hour=hour, minute=minute)
        else:
            # Default to 2 PM if no time specified
            logger.info("No time specified, defaulting to 2:00 PM")
            meeting_datetime = meeting_datetime.replace(hour=14, minute=0)
        
        # Return success with meeting details
        return {
            "success": True,
            "meeting_details": {
                'title': subject.title(),
                'participants': emails,
                'start_datetime': meeting_datetime,
                'duration': duration,
                'description': f"Meeting scheduled via voice command: {voice_text}"
            }
        }
    
    except Exception as e:
        logger.error(f"Error parsing meeting request with contacts: {e}")
        return {
            "success": False,
            "error": f"Error parsing meeting request: {str(e)}"
        }

def process_voice_meeting_request(voice_text: str) -> Optional[Dict[str, Any]]:
    """Process voice text to extract meeting details."""
    if not voice_text:
        return None
    
    logger.info(f"Processing voice meeting request: {voice_text}")
    
    # Try the enhanced parser first
    try:
        result = parse_meeting_request_with_contacts(voice_text)
        if result["success"]:
            return result["meeting_details"]
    except Exception as e:
        logger.error(f"Enhanced parsing failed, falling back to basic parser: {e}")
        
    # Fall back to the original parser if needed
    return parse_meeting_request(voice_text)

def _clean_duplicate_signatures(body: str) -> str:
    """Remove duplicate signatures that might be generated by AI."""
    import re
    
    # Common signature patterns
    signature_patterns = [
        r'\n\n(Best regards?,?)\n([A-Za-z\s]+)\n*$',
        r'\n\n(Sincerely,?)\n([A-Za-z\s]+)\n*$',
        r'\n\n(Thanks?,?)\n([A-Za-z\s]+)\n*$',
        r'\n\n(Cheers?,?)\n([A-Za-z\s]+)\n*$',
        r'\n\n(Warm regards?,?)\n([A-Za-z\s]+)\n*$',
        r'\n\n(Kind regards?,?)\n([A-Za-z\s]+)\n*$',
        r'\n\n(Best,?)\n([A-Za-z\s]+)\n*$',
    ]
    
    # Remove any existing signatures
    for pattern in signature_patterns:
        body = re.sub(pattern, '', body, flags=re.IGNORECASE)
    
    # Also remove standalone closing phrases that might appear at the end
    standalone_closings = [
        r'\n\n(Best regards?\.?)$',
        r'\n\n(Sincerely\.?)$',
        r'\n\n(Thanks?\.?)$',
        r'\n\n(Cheers?\.?)$',
        r'\n\n(Best\.?)$',
    ]
    
    for pattern in standalone_closings:
        body = re.sub(pattern, '', body, flags=re.IGNORECASE)
    
    return body.strip()


def _get_user_name() -> str:
    """Get the user's name from their Google account."""
    logger.info("_get_user_name() called - starting user name retrieval")
    try:
        # Import here to avoid circular imports
        from services.auth_service import AuthService
        
        auth_service = AuthService()
        logger.info("AuthService created, checking authentication status")
        
        if not auth_service.is_authenticated():
            logger.warning("User is not authenticated")
            return "User"
            
        user_info = auth_service.get_user_info()
        
        logger.info(f"Retrieved user info: {user_info}")  # Debug log
        
        # Try to get the name in order of preference
        if user_info and 'name' in user_info:
            name = user_info['name']
            logger.info(f"Using full name: {name}")
            return name
        elif user_info and 'given_name' in user_info:
            if 'family_name' in user_info:
                name = f"{user_info['given_name']} {user_info['family_name']}"
                logger.info(f"Using given + family name: {name}")
                return name
            else:
                name = user_info['given_name']
                logger.info(f"Using given name only: {name}")
                return name
        elif user_info and 'email' in user_info:
            # Extract name from email as fallback
            email = user_info['email']
            name_part = email.split('@')[0]
            # Convert dots and underscores to spaces and title case
            name = name_part.replace('.', ' ').replace('_', ' ').title()
            logger.info(f"Using name from email: {name}")
            return name
        else:
            logger.warning("No user info available, extracting from email if possible")
            # Try to get email from credentials/token to extract name
            try:
                creds = auth_service.get_credentials()
                if creds and hasattr(creds, 'token'):
                    # Try to get user info again
                    user_info = auth_service.get_user_info()
                    if user_info and 'email' in user_info:
                        email = user_info['email']
                        name_part = email.split('@')[0]
                        name = name_part.replace('.', ' ').replace('_', ' ').title()
                        logger.info(f"Extracted name from email: {name}")
                        return name
                logger.warning("Could not extract name from credentials")
                return "User"  # Generic fallback
            except:
                logger.warning("Using generic fallback name")
                return "User"
            
    except Exception as e:
        logger.error(f"Could not get user name from Google account: {e}")
        return "User"  # Generic fallback

def remove_existing_signature(text):
    """Remove any existing signatures from the text to prevent duplicates."""
    if not text:
        return text
    
    logger.info(f"Removing signatures from text: '{text}'")
    
    # Common signature patterns to remove (more comprehensive)
    signature_patterns = [
        # Basic signature closings only (without names)
        r'\n\s*Best regards?,?\s*$',
        r'\n\s*Sincerely,?\s*$',
        r'\n\s*Kind regards?,?\s*$',
        r'\n\s*Warm regards?,?\s*$',
        r'\n\s*Thank you,?\s*$',
        r'\n\s*Cheers,?\s*$',
        r'\n\s*Thanks,?\s*$',
        r'\n\s*Regards?,?\s*$',
        # Remove specific placeholders
        r'\n\s*\[Your Name\]\s*',
        r'\n\s*\[Name\]\s*',
        r'\n\s*\[your name\]\s*',
        r'\n\s*Your Name\s*$',
        # Remove signature blocks with placeholders only
        r'(?:Best regards?|Sincerely|Kind regards?|Warm regards?|Thank you|Cheers|Thanks|Regards?),?\s*[\n\r]*\s*\[.*?\]\s*$',
        # Remove complete signature blocks with "Your Name" specifically
        r'(?:Best regards?|Sincerely|Kind regards?|Warm regards?|Thank you|Cheers|Thanks|Regards?),?\s*[\n\r]*\s*Your Name\s*$',
        # Remove multiple consecutive signature patterns
        r'(\n\s*(?:Best regards?|Sincerely|Kind regards?|Warm regards?|Thank you|Cheers|Thanks|Regards?),?\s*)+',
    ]
    
    cleaned_text = text
    for i, pattern in enumerate(signature_patterns):
        before_clean = cleaned_text
        cleaned_text = re.sub(pattern, '', cleaned_text, flags=re.IGNORECASE | re.MULTILINE)
        if before_clean != cleaned_text:
            logger.info(f"Pattern {i} matched and removed text: '{before_clean}' -> '{cleaned_text}'")
    
    # Remove trailing whitespace and newlines
    cleaned_text = cleaned_text.rstrip()
    
    # Remove multiple consecutive newlines at the end
    cleaned_text = re.sub(r'\n{3,}$', '\n\n', cleaned_text)
    
    logger.info(f"Final cleaned text: '{cleaned_text}'")
    return cleaned_text
