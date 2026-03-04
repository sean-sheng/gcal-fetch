"""Data models for calendar events."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict
from dateutil import parser as dateutil_parser


@dataclass
class Event:
    """Represents a Google Calendar event."""
    id: Optional[str]              # Google Calendar event ID (None for new events)
    title: str                     # Event summary/title
    start: datetime                # Start time (timezone-aware)
    end: datetime                  # End time (timezone-aware)
    location: Optional[str] = None
    description: Optional[str] = None
    attendees: List[str] = field(default_factory=list)  # List of email addresses

    @classmethod
    def from_api_response(cls, api_event: Dict) -> 'Event':
        """
        Convert Google Calendar API response to Event object.

        Args:
            api_event: Event dict from Calendar API

        Returns:
            Event object
        """
        # Parse start and end times
        start_data = api_event.get('start', {})
        end_data = api_event.get('end', {})

        # Handle both dateTime and date (all-day events)
        if 'dateTime' in start_data:
            start = dateutil_parser.isoparse(start_data['dateTime'])
        else:
            # All-day event
            start = dateutil_parser.isoparse(start_data['date'])

        if 'dateTime' in end_data:
            end = dateutil_parser.isoparse(end_data['dateTime'])
        else:
            # All-day event
            end = dateutil_parser.isoparse(end_data['date'])

        # Extract attendees
        attendees = []
        if 'attendees' in api_event:
            attendees = [a['email'] for a in api_event['attendees'] if 'email' in a]

        return cls(
            id=api_event.get('id'),
            title=api_event.get('summary', '(No title)'),
            start=start,
            end=end,
            location=api_event.get('location'),
            description=api_event.get('description'),
            attendees=attendees
        )

    def to_api_format(self) -> Dict:
        """
        Convert Event object to Google Calendar API format.

        Returns:
            Dict ready for Calendar API calls
        """
        event_data = {
            'summary': self.title,
            'start': {
                'dateTime': self.start.isoformat(),
                'timeZone': str(self.start.tzinfo) if self.start.tzinfo else 'UTC',
            },
            'end': {
                'dateTime': self.end.isoformat(),
                'timeZone': str(self.end.tzinfo) if self.end.tzinfo else 'UTC',
            },
        }

        if self.location:
            event_data['location'] = self.location

        if self.description:
            event_data['description'] = self.description

        if self.attendees:
            event_data['attendees'] = [{'email': email} for email in self.attendees]

        return event_data


@dataclass
class CalendarMetadata:
    """Metadata from markdown frontmatter."""
    calendar_id: str
    fetched_at: datetime
    start_date: datetime
    end_date: datetime
    timezone: str
