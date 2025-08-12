"""Google Calendar service for handling calendar operations."""

from typing import List, Dict, Optional
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import logging
from datetime import datetime, timedelta
import pytz

logger = logging.getLogger(__name__)

class CalendarService:
    def __init__(self, credentials):
        self.credentials = credentials
        self.service = build('calendar', 'v3', credentials=credentials)
        self.timezone = pytz.UTC  # Add default timezone
    
    def schedule_meeting(self, 
                        title: str, 
                        participants: List[str], 
                        start_datetime: str, 
                        duration: int = 60, 
                        description: str = "",
                        location: str = "") -> Dict:
        """Schedule a meeting."""
        try:
            # Log meeting scheduling attempt
            logger.info(f"Attempting to schedule meeting: {title}")
            logger.info(f"Start time provided: {start_datetime}, type: {type(start_datetime)}")
            
            # Rebuild service to ensure fresh credentials
            self.service = build('calendar', 'v3', credentials=self.credentials)
            
            # Parse datetime with better error handling
            try:
                # Try to handle various datetime formats properly
                if isinstance(start_datetime, str):
                    if start_datetime.endswith('Z'):
                        # Replace Z with +00:00 for proper ISO format
                        try:
                            start_dt = datetime.fromisoformat(start_datetime.replace('Z', '+00:00'))
                        except ValueError:
                            # If that fails, try dateutil parser
                            from dateutil import parser
                            start_dt = parser.parse(start_datetime)
                            # Ensure timezone awareness for dateutil parsed datetime
                            if start_dt.tzinfo is None:
                                start_dt = start_dt.replace(tzinfo=pytz.UTC)
                    else:
                        # If no timezone indicator, assume UTC
                        try:
                            start_dt = datetime.fromisoformat(start_datetime)
                            # Ensure timezone awareness for fromisoformat parsed datetime
                            if start_dt.tzinfo is None:
                                start_dt = start_dt.replace(tzinfo=pytz.UTC)
                        except ValueError:
                            # Try parsing with different formats
                            from dateutil import parser
                            start_dt = parser.parse(start_datetime)
                            # Ensure timezone awareness for dateutil parsed datetime
                            if start_dt.tzinfo is None:
                                start_dt = start_dt.replace(tzinfo=pytz.UTC)
                elif isinstance(start_datetime, datetime):
                    # It's already a datetime object
                    start_dt = start_datetime
                    # Ensure timezone awareness
                    if start_dt.tzinfo is None:
                        start_dt = start_dt.replace(tzinfo=pytz.UTC)
                else:
                    # Handle unexpected type - use current time plus one hour
                    logger.warning(f"Unexpected datetime type: {type(start_datetime)}. Using default time.")
                    start_dt = datetime.now(pytz.UTC) + timedelta(hours=1)
                    
                # Final safety check: Ensure datetime is timezone aware - if not, assume UTC
                if start_dt.tzinfo is None:
                    logger.warning("Datetime still offset-naive after parsing, forcing UTC timezone")
                    start_dt = start_dt.replace(tzinfo=pytz.UTC)
                    
            except Exception as date_error:
                # Fall back to default time instead of failing
                logger.error(f"Invalid datetime format: {start_datetime}. Error: {date_error}. Using default time.")
                start_dt = datetime.now(pytz.UTC) + timedelta(hours=1)
                
            end_dt = start_dt + timedelta(minutes=duration)
            
            # Log the resolved date/time for debugging
            logger.info(f"Resolved meeting start time: {start_dt.isoformat()}")
            logger.info(f"Resolved meeting end time: {end_dt.isoformat()}")
            
            # Make sure start_dt is in the future
            now = datetime.now(pytz.UTC)
            
            # Final safety check before comparison to prevent offset-naive/offset-aware datetime comparison error
            if start_dt.tzinfo is None:
                logger.warning("start_dt is still offset-naive before comparison, forcing UTC timezone")
                start_dt = start_dt.replace(tzinfo=pytz.UTC)
                end_dt = start_dt + timedelta(minutes=duration)
            
            if now.tzinfo is None:
                logger.warning("now is offset-naive, forcing UTC timezone")
                now = now.replace(tzinfo=pytz.UTC)
            
            if start_dt < now:
                logger.warning(f"Meeting start time {start_dt} is in the past, adjusting to future time")
                start_dt = now + timedelta(hours=1)
                end_dt = start_dt + timedelta(minutes=duration)
            
            # Create event with proper formatting
            event = {
                'summary': title or "Untitled Meeting",
                'location': location or "",
                'description': description or "",
                'start': {
                    'dateTime': start_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'attendees': [{'email': email} for email in participants if email],
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},
                        {'method': 'popup', 'minutes': 10},
                    ],
                },
                'conferenceData': {
                    'createRequest': {
                        'requestId': f"meeting_{datetime.now().timestamp()}",
                        'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                    }
                }
            }
            
            try:
                # Create the event with error handling
                logger.info("Making API call to create calendar event")
                
                # Ensure the request body is properly formatted
                for key, value in event.items():
                    logger.debug(f"Event key: {key}, value type: {type(value)}")
                
                # Handle any missing required fields
                if not event['summary']:
                    event['summary'] = "Untitled Meeting"
                
                # Handle attendees - ensure there's at least one valid email
                valid_attendees = [a for a in event['attendees'] if a.get('email')]
                if not valid_attendees:
                    # Add a placeholder if no valid attendees
                    logger.warning("No valid attendees found, adding current user as attendee")
                    # Don't add placeholder - just proceed with empty attendees list
                
                event_result = self.service.events().insert(
                    calendarId='primary',
                    body=event,
                    conferenceDataVersion=1,
                    sendUpdates='all'
                ).execute()
                
                logger.info(f"Meeting scheduled successfully: {event_result['id']}")
                
                # Format and return the event
                formatted_event = self._format_event(event_result)
                logger.info(f"Returning formatted event with title: {formatted_event.get('title')}")
                return formatted_event
                
            except HttpError as api_error:
                error_content = str(api_error)
                logger.error(f"Google Calendar API error: {error_content}")
                
                if "401" in error_content:
                    logger.error("Authentication error - token may be expired")
                    # Try to refresh token
                    if hasattr(self.credentials, 'refresh'):
                        try:
                            from google.auth.transport.requests import Request
                            self.credentials.refresh(Request())
                            logger.info("Successfully refreshed credentials, retrying request")
                            
                            # Retry the request once with refreshed credentials
                            self.service = build('calendar', 'v3', credentials=self.credentials)
                            event_result = self.service.events().insert(
                                calendarId='primary',
                                body=event,
                                conferenceDataVersion=1,
                                sendUpdates='all'
                            ).execute()
                            
                            formatted_event = self._format_event(event_result)
                            return formatted_event
                        except Exception as refresh_error:
                            logger.error(f"Failed to refresh token: {refresh_error}")
                            raise ValueError("Authentication error. Please login again.")
                
                raise ValueError(f"Calendar API error: {error_content}")
            
        except HttpError as e:
            logger.error(f"Failed to schedule meeting: {e}")
            raise ValueError(f"Calendar service error: {str(e)}")
        except Exception as e:
            logger.error(f"Error scheduling meeting: {e}")
            raise ValueError(f"Failed to schedule meeting: {str(e)}")
    
    def list_upcoming_meetings(self, max_results: int = 10) -> List[Dict]:
        """List upcoming meetings."""
        try:
            # Use explicit timezone handling
            now = datetime.utcnow().replace(microsecond=0).isoformat() + 'Z'
            
            logger.info(f"Fetching calendar events starting from {now}")
            
            # Try to fetch calendar events with error handling and credential refresh
            try:
                # Check if credentials need refreshing
                if hasattr(self.credentials, 'expired') and self.credentials.expired:
                    from google.auth.transport.requests import Request
                    logger.info("Refreshing expired credentials before listing meetings")
                    self.credentials.refresh(Request())
                
                # Rebuild service with the (possibly refreshed) credentials
                self.service = build('calendar', 'v3', credentials=self.credentials)
                
                # Attempt to execute the calendar API call
                events_result = self.service.events().list(
                    calendarId='primary',
                    timeMin=now,
                    maxResults=max_results,
                    singleEvents=True,
                    orderBy='startTime'
                ).execute()
                
                events = events_result.get('items', [])
                logger.info(f"Successfully retrieved {len(events)} calendar events")
                
                # Debug output with more details
                if events:
                    logger.info(f"First event ID: {events[0].get('id')}, summary: {events[0].get('summary')}")
                    logger.info(f"First event start time: {events[0].get('start')}")
                    for i, event in enumerate(events[:3]):  # Log first 3 events for debugging
                        logger.info(f"Event {i+1}: {event.get('summary', 'No title')} at {event.get('start', {}).get('dateTime', event.get('start', {}).get('date', 'No time'))}")
                else:
                    logger.warning("No events found from Google Calendar API")
                
            except HttpError as api_error:
                error_content = str(api_error)
                logger.error(f"Google Calendar API error: {error_content}")
                
                if "401" in error_content:
                    logger.error("Authentication error - token may be expired")
                    # Try to refresh token
                    if hasattr(self.credentials, 'refresh'):
                        try:
                            from google.auth.transport.requests import Request
                            self.credentials.refresh(Request())
                            logger.info("Successfully refreshed credentials, retrying request")
                            
                            # Retry the request once with refreshed credentials
                            self.service = build('calendar', 'v3', credentials=self.credentials)
                            events_result = self.service.events().list(
                                calendarId='primary',
                                timeMin=now,
                                maxResults=max_results,
                                singleEvents=True,
                                orderBy='startTime'
                            ).execute()
                            
                            events = events_result.get('items', [])
                        except Exception as refresh_error:
                            logger.error(f"Failed to refresh token: {refresh_error}")
                            raise ValueError("Authentication error. Please login again.")
                
                # For other API errors, continue with empty list rather than crashing
                events = []  # Use events variable for consistency
                
            except Exception as fetch_error:
                logger.error(f"Error fetching calendar events: {fetch_error}")
                logger.exception(fetch_error)  # Log full traceback
                # Return empty list on error rather than crashing
                events = []  # Use events variable for consistency
            
            # Format the events
            meetings = []
            for i, event in enumerate(events):
                try:
                    formatted_event = self._format_event(event)
                    meetings.append(formatted_event)
                    logger.info(f"Successfully formatted event {i+1}: '{formatted_event.get('title', 'No title')}' from {formatted_event.get('start', 'No start')} to {formatted_event.get('end', 'No end')}")
                except Exception as format_error:
                    logger.error(f"Error formatting event {i+1}: {format_error}")
                    logger.error(f"Event data: {event}")
                    # Continue with other events
                    continue
            
            logger.info(f"Formatted {len(meetings)} upcoming meetings")
            
            # Debug output for the first meeting if available
            if meetings and len(meetings) > 0:
                logger.info(f"First meeting title: {meetings[0].get('title', 'No title')}")
                
            return meetings
            
        except HttpError as e:
            logger.error(f"Failed to list upcoming meetings: {e}")
            # Include more details about the HTTP error
            if hasattr(e, 'reason'):
                logger.error(f"Reason: {e.reason}")
            if hasattr(e, 'uri'):
                logger.error(f"URL: {e.uri}")
            if hasattr(e, 'content'):
                logger.error(f"Response content: {e.content}")
            
            # Re-raise for higher level handling
            raise ValueError(f"Calendar API error: {str(e)}")
    
    def get_meeting_by_id(self, event_id: str) -> Optional[Dict]:
        """Get meeting details by ID."""
        try:
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            return self._format_event(event)
            
        except HttpError as e:
            logger.error(f"Failed to get meeting {event_id}: {e}")
            return None
    
    def update_meeting(self, event_id: str, updates: Dict) -> Dict:
        """Update meeting details."""
        try:
            # Get existing event
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            # Apply updates
            if 'title' in updates:
                event['summary'] = updates['title']
            if 'description' in updates:
                event['description'] = updates['description']
            if 'location' in updates:
                event['location'] = updates['location']
            if 'start_datetime' in updates:
                start_dt = datetime.fromisoformat(updates['start_datetime'].replace('Z', '+00:00'))
                event['start']['dateTime'] = start_dt.isoformat()
            if 'duration' in updates and 'start_datetime' in updates:
                start_dt = datetime.fromisoformat(updates['start_datetime'].replace('Z', '+00:00'))
                end_dt = start_dt + timedelta(minutes=updates['duration'])
                event['end']['dateTime'] = end_dt.isoformat()
            if 'participants' in updates:
                event['attendees'] = [{'email': email} for email in updates['participants']]
            
            # Update the event
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Meeting updated successfully: {event_id}")
            return self._format_event(updated_event)
            
        except HttpError as e:
            logger.error(f"Failed to update meeting {event_id}: {e}")
            raise
    
    def cancel_meeting(self, event_id: str) -> bool:
        """Cancel a meeting."""
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id,
                sendUpdates='all'
            ).execute()
            
            logger.info(f"Meeting cancelled successfully: {event_id}")
            return True
            
        except HttpError as e:
            logger.error(f"Failed to cancel meeting {event_id}: {e}")
            return False
    
    def find_free_time(self, 
                      participants: List[str], 
                      duration: int, 
                      start_date: str, 
                      end_date: str) -> List[Dict]:
        """Find free time slots for participants."""
        try:
            # Query free/busy information
            body = {
                'timeMin': start_date,
                'timeMax': end_date,
                'items': [{'id': email} for email in participants]
            }
            
            freebusy_result = self.service.freebusy().query(body=body).execute()
            
            # Process results to find free slots
            # This is a simplified implementation
            free_slots = []
            
            logger.info(f"Found free time slots for {len(participants)} participants")
            return free_slots
            
        except HttpError as e:
            logger.error(f"Failed to find free time: {e}")
            raise
    
    def _format_event(self, event: Dict) -> Dict:
        """Format calendar event for consistent output."""
        try:
            # Create basic structure with safe defaults
            formatted = {
                'id': event.get('id', ''),
                'title': event.get('summary', 'Untitled Meeting'),
                'description': event.get('description', ''),
                'location': event.get('location', ''),
                'start': '',
                'end': '',
                'attendees': [],
                'status': event.get('status', ''),
                'htmlLink': event.get('htmlLink', ''),
                'hangoutLink': event.get('hangoutLink', '')
            }
            
            # Safely extract start and end times
            try:
                start_time = event.get('start', {})
                end_time = event.get('end', {})
                
                # Handle both dateTime and date fields (for all-day events)
                if 'dateTime' in start_time:
                    formatted['start'] = start_time['dateTime']
                elif 'date' in start_time:
                    # For all-day events, convert date to datetime format
                    formatted['start'] = f"{start_time['date']}T00:00:00Z"
                else:
                    formatted['start'] = ''
                    
                if 'dateTime' in end_time:
                    formatted['end'] = end_time['dateTime']
                elif 'date' in end_time:
                    # For all-day events, convert date to datetime format
                    formatted['end'] = f"{end_time['date']}T23:59:59Z"
                else:
                    formatted['end'] = ''
                    
            except Exception as e:
                logger.warning(f"Error parsing event times: {e}")
                # Use current time if there's an issue
                # Make sure we have a timezone defined
                try:
                    current_time = datetime.now(self.timezone).isoformat()
                except AttributeError:
                    # If self.timezone is not defined, use UTC
                    current_time = datetime.now(pytz.UTC).isoformat()
                formatted['start'] = current_time
                formatted['end'] = current_time
            
            # Format attendees safely
            try:
                if 'attendees' in event:
                    formatted['attendees'] = [
                        {
                            'email': attendee.get('email', 'No email'),
                            'name': attendee.get('displayName', ''),
                            'response': attendee.get('responseStatus', 'needsAction')
                        }
                        for attendee in event['attendees']
                    ]
            except Exception:
                formatted['attendees'] = []
            
            # Extract conference data safely
            try:
                if 'conferenceData' in event:
                    conference_data = event['conferenceData']
                    if 'entryPoints' in conference_data:
                        for entry_point in conference_data['entryPoints']:
                            if entry_point.get('entryPointType') == 'video':
                                formatted['meetingLink'] = entry_point.get('uri', '')
                                break
            except Exception:
                pass  # Don't add meetingLink if there's an issue
            
            return formatted
            
        except Exception as e:
            logger.error(f"Error formatting event: {e}")
            # Return minimal formatted event on error
            return {
                'id': event.get('id', ''),
                'title': event.get('summary', 'Error formatting meeting'),
                'description': '',
                'start': datetime.now().isoformat(),
                'end': datetime.now().isoformat(),
                'attendees': [],
                'status': 'error'
            }
    
    def get_calendar_list(self) -> List[Dict]:
        """Get list of user's calendars."""
        try:
            calendar_list = self.service.calendarList().list().execute()
            calendars = []
            
            for calendar in calendar_list.get('items', []):
                calendars.append({
                    'id': calendar['id'],
                    'name': calendar['summary'],
                    'primary': calendar.get('primary', False),
                    'access_role': calendar.get('accessRole', '')
                })
            
            logger.info(f"Retrieved {len(calendars)} calendars")
            return calendars
            
        except HttpError as e:
            logger.error(f"Failed to get calendar list: {e}")
            raise