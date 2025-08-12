"""Gmail service for handling email operations."""

import base64
import email
from typing import List, Dict, Optional
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import logging
from datetime import datetime
import re

logger = logging.getLogger(__name__)

class GmailService:
    def __init__(self, credentials):
        self.credentials = credentials
        self.service = build('gmail', 'v1', credentials=credentials)
    
    def list_unread_emails(self, max_results: int = 10) -> List[Dict]:
        """List unread emails."""
        try:
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            emails = []
            
            for message in messages:
                email_data = self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)
            
            logger.info(f"Retrieved {len(emails)} unread emails")
            return emails
            
        except HttpError as e:
            logger.error(f"Failed to list unread emails: {e}")
            raise
    
    def get_email_details(self, message_id: str) -> Optional[Dict]:
        """Get detailed email information (public method)."""
        email_details = self._get_email_details(message_id)
        if email_details:
            # Normalize the field names for consistency
            return {
                'id': email_details['id'],
                'thread_id': email_details['thread_id'],
                'subject': email_details['subject'],
                'sender': email_details['from'],  # Normalize 'from' to 'sender'
                'to': email_details['to'],
                'date': email_details['date'],
                'body': email_details['body'],
                'snippet': email_details['snippet'],
                'label_ids': email_details['label_ids']
            }
        return None
    
    def _get_email_details(self, message_id: str) -> Optional[Dict]:
        """Get detailed email information."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            headers = message['payload'].get('headers', [])
            header_dict = {h['name']: h['value'] for h in headers}
            
            # Extract email body
            body = self._extract_email_body(message['payload'])
            
            email_data = {
                'id': message_id,
                'thread_id': message['threadId'],
                'subject': header_dict.get('Subject', ''),
                'from': header_dict.get('From', ''),
                'to': header_dict.get('To', ''),
                'date': header_dict.get('Date', ''),
                'body': body,
                'snippet': message.get('snippet', ''),
                'label_ids': message.get('labelIds', [])
            }
            
            return email_data
            
        except HttpError as e:
            logger.error(f"Failed to get email details for {message_id}: {e}")
            return None
    
    def _extract_email_body(self, payload: Dict) -> str:
        """Extract email body from payload."""
        body = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html' and not body:
                    if 'data' in part['body']:
                        html_body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        # Simple HTML to text conversion
                        body = re.sub(r'<[^>]+>', '', html_body)
        else:
            if payload['mimeType'] == 'text/plain':
                if 'data' in payload['body']:
                    body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
        
        return body.strip()
    
    def send_email(self, to: str, subject: str, body: str, thread_id: str = None) -> Dict:
        """Send an email."""
        try:
            message = self._create_message(to, subject, body, thread_id)
            
            result = self.service.users().messages().send(
                userId='me',
                body=message
            ).execute()
            
            logger.info(f"Email sent successfully: {result['id']}")
            return result
            
        except HttpError as e:
            logger.error(f"Failed to send email: {e}")
            raise
    
    def _create_message(self, to: str, subject: str, body: str, thread_id: str = None) -> Dict:
        """Create email message."""
        message = email.message.EmailMessage()
        message['To'] = to
        message['Subject'] = subject
        message.set_content(body)
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        email_message = {'raw': raw_message}
        if thread_id:
            email_message['threadId'] = thread_id
        
        return email_message
    
    def mark_as_read(self, message_ids: List[str]) -> bool:
        """Mark emails as read."""
        try:
            self.service.users().messages().batchModify(
                userId='me',
                body={
                    'ids': message_ids,
                    'removeLabelIds': ['UNREAD']
                }
            ).execute()
            
            logger.info(f"Marked {len(message_ids)} emails as read")
            return True
            
        except HttpError as e:
            logger.error(f"Failed to mark emails as read: {e}")
            return False
    
    def get_email_by_id(self, message_id: str) -> Optional[Dict]:
        """Get specific email by ID."""
        return self._get_email_details(message_id)
    
    def search_emails(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search emails with query."""
        try:
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            emails = []
            
            for message in messages:
                email_data = self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)
            
            logger.info(f"Found {len(emails)} emails matching query: {query}")
            return emails
            
        except HttpError as e:
            logger.error(f"Failed to search emails: {e}")
            raise
    
    def get_thread_messages(self, thread_id: str) -> List[Dict]:
        """Get all messages in a thread."""
        try:
            thread = self.service.users().threads().get(
                userId='me',
                id=thread_id
            ).execute()
            
            messages = []
            for message in thread['messages']:
                email_data = self._get_email_details(message['id'])
                if email_data:
                    messages.append(email_data)
            
            logger.info(f"Retrieved {len(messages)} messages in thread {thread_id}")
            return messages
            
        except HttpError as e:
            logger.error(f"Failed to get thread messages: {e}")
            raise