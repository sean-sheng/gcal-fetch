"""Tests for Google Calendar API client."""
import pytest
from unittest.mock import Mock
from gcal_fetch.google_api import CalendarClient


@pytest.fixture
def mock_service():
    """Mock Google Calendar API service."""
    service = Mock()
    events = service.events.return_value
    return service, events


def test_create_event(mock_service):
    """Test creating an event."""
    service, events = mock_service
    events.insert.return_value.execute.return_value = {'id': 'new123'}

    client = CalendarClient.__new__(CalendarClient)
    client.service = service

    event_data = {
        'summary': 'Test Event',
        'start': {'dateTime': '2026-03-03T10:00:00-08:00'},
        'end': {'dateTime': '2026-03-03T11:00:00-08:00'}
    }

    event_id = client.create_event('test@example.com', event_data)

    assert event_id == 'new123'
    events.insert.assert_called_once()


def test_update_event(mock_service):
    """Test updating an event."""
    service, events = mock_service
    events.update.return_value.execute.return_value = {'id': 'abc123'}

    client = CalendarClient.__new__(CalendarClient)
    client.service = service

    event_data = {
        'summary': 'Updated Event',
        'start': {'dateTime': '2026-03-03T14:00:00-08:00'},
        'end': {'dateTime': '2026-03-03T15:00:00-08:00'}
    }

    client.update_event('test@example.com', 'abc123', event_data)

    events.update.assert_called_once_with(
        calendarId='test@example.com',
        eventId='abc123',
        body=event_data
    )


def test_delete_event(mock_service):
    """Test deleting an event."""
    service, events = mock_service
    events.delete.return_value.execute.return_value = {}

    client = CalendarClient.__new__(CalendarClient)
    client.service = service

    client.delete_event('test@example.com', 'abc123')

    events.delete.assert_called_once_with(
        calendarId='test@example.com',
        eventId='abc123'
    )
