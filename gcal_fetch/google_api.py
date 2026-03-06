"""Google Calendar API client."""
from datetime import datetime
from typing import List, Dict, Optional
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class CalendarClient:
    """Wrapper around Google Calendar API v3."""

    def __init__(self, token: str, quota_project_id: Optional[str] = None):
        """
        Initialize Calendar API client with OAuth token.

        Args:
            token: OAuth access token from gcloud
            quota_project_id: Optional quota project for billing
        """
        self.credentials = Credentials(token=token, quota_project_id=quota_project_id)
        self.service = build('calendar', 'v3', credentials=self.credentials)

    def list_events(
        self,
        calendar_id: str,
        start_date: datetime,
        end_date: datetime,
        timezone: str = 'America/Los_Angeles'
    ) -> List[Dict]:
        """
        Fetch events in date range.

        Args:
            calendar_id: Calendar ID (e.g., 'sean.sheng@unity3d.com')
            start_date: Start of date range
            end_date: End of date range
            timezone: Timezone for event times

        Returns:
            List of event dictionaries from Calendar API

        Raises:
            HttpError: If API call fails
        """
        try:
            # Convert datetime to RFC3339 format
            time_min = start_date.isoformat() + 'Z' if start_date.tzinfo is None else start_date.isoformat()
            time_max = end_date.isoformat() + 'Z' if end_date.tzinfo is None else end_date.isoformat()

            events_result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                timeZone=timezone,
                singleEvents=True,  # Expand recurring events
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])

            # Handle pagination if there are more results
            while 'nextPageToken' in events_result:
                page_token = events_result['nextPageToken']
                events_result = self.service.events().list(
                    calendarId=calendar_id,
                    timeMin=time_min,
                    timeMax=time_max,
                    timeZone=timezone,
                    singleEvents=True,
                    orderBy='startTime',
                    pageToken=page_token
                ).execute()
                events.extend(events_result.get('items', []))

            return events

        except HttpError as e:
            if e.resp.status == 404:
                raise ValueError(f"Calendar '{calendar_id}' not found. Verify the calendar ID is correct.")
            elif e.resp.status == 403:
                raise ValueError(
                    f"Access denied to calendar '{calendar_id}'.\n\n"
                    "Make sure:\n"
                    "1. You are authenticated as the calendar owner, OR\n"
                    "2. The calendar is shared with your account with view permissions"
                )
            else:
                raise

    def get_event(self, calendar_id: str, event_id: str) -> Dict:
        """
        Fetch single event by ID.

        Args:
            calendar_id: Calendar ID
            event_id: Event ID

        Returns:
            Event dictionary from Calendar API
        """
        return self.service.events().get(
            calendarId=calendar_id,
            eventId=event_id
        ).execute()

    def create_event(self, calendar_id: str, event_data: Dict) -> str:
        """
        Create new event.

        Args:
            calendar_id: Calendar ID
            event_data: Event details (from Event.to_api_format())

        Returns:
            Created event ID
        """
        event = self.service.events().insert(
            calendarId=calendar_id,
            body=event_data
        ).execute()
        return event['id']

    def update_event(self, calendar_id: str, event_id: str, event_data: Dict) -> None:
        """
        Update existing event.

        Args:
            calendar_id: Calendar ID
            event_id: Event ID to update
            event_data: Updated event details
        """
        self.service.events().update(
            calendarId=calendar_id,
            eventId=event_id,
            body=event_data
        ).execute()

    def delete_event(self, calendar_id: str, event_id: str) -> None:
        """
        Delete event.

        Args:
            calendar_id: Calendar ID
            event_id: Event ID to delete
        """
        self.service.events().delete(
            calendarId=calendar_id,
            eventId=event_id
        ).execute()
