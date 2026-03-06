"""Tests for calendar sync logic."""
import pytest
from datetime import datetime
from zoneinfo import ZoneInfo
from unittest.mock import Mock
from gcal_fetch.sync import CalendarSync, SyncChanges
from gcal_fetch.models import Event


@pytest.fixture
def sample_events():
    """Sample events for testing."""
    tz = ZoneInfo("America/Los_Angeles")

    return {
        'existing': Event(
            id='abc123',
            title='Existing Meeting',
            start=datetime(2026, 3, 3, 9, 0, tzinfo=tz),
            end=datetime(2026, 3, 3, 10, 0, tzinfo=tz)
        ),
        'modified': Event(
            id='def456',
            title='Modified Meeting',  # Title changed
            start=datetime(2026, 3, 3, 14, 0, tzinfo=tz),  # Time changed
            end=datetime(2026, 3, 3, 15, 0, tzinfo=tz),
            location='New Location'  # Location changed
        ),
        'original': Event(
            id='def456',
            title='Original Meeting',
            start=datetime(2026, 3, 3, 13, 0, tzinfo=tz),
            end=datetime(2026, 3, 3, 14, 0, tzinfo=tz),
            location='Old Location'
        ),
        'new': Event(
            id=None,  # No ID = new event
            title='New Event',
            start=datetime(2026, 3, 4, 10, 0, tzinfo=tz),
            end=datetime(2026, 3, 4, 11, 0, tzinfo=tz)
        ),
        'deleted': Event(
            id='ghi789',
            title='To Be Deleted',
            start=datetime(2026, 3, 5, 15, 0, tzinfo=tz),
            end=datetime(2026, 3, 5, 16, 0, tzinfo=tz)
        )
    }


def test_detect_changes_creates(sample_events):
    """Test detecting new events to create."""
    markdown_events = [sample_events['new']]
    calendar_events = []

    sync = CalendarSync(client=None)
    changes = sync.detect_changes(markdown_events, calendar_events)

    assert len(changes.to_create) == 1
    assert changes.to_create[0].title == 'New Event'
    assert len(changes.to_update) == 0
    assert len(changes.to_delete) == 0


def test_detect_changes_updates(sample_events):
    """Test detecting modified events."""
    markdown_events = [sample_events['modified']]
    calendar_events = [sample_events['original']]

    sync = CalendarSync(client=None)
    changes = sync.detect_changes(markdown_events, calendar_events)

    assert len(changes.to_create) == 0
    assert len(changes.to_update) == 1
    assert changes.to_update[0].title == 'Modified Meeting'
    assert len(changes.to_delete) == 0


def test_detect_changes_deletes(sample_events):
    """Test detecting deleted events."""
    markdown_events = []
    calendar_events = [sample_events['deleted']]

    sync = CalendarSync(client=None)
    changes = sync.detect_changes(markdown_events, calendar_events)

    assert len(changes.to_create) == 0
    assert len(changes.to_update) == 0
    assert len(changes.to_delete) == 1
    assert changes.to_delete[0] == 'ghi789'


def test_detect_changes_no_changes(sample_events):
    """Test when markdown and calendar are in sync."""
    markdown_events = [sample_events['existing']]
    calendar_events = [sample_events['existing']]

    sync = CalendarSync(client=None)
    changes = sync.detect_changes(markdown_events, calendar_events)

    assert len(changes.to_create) == 0
    assert len(changes.to_update) == 0
    assert len(changes.to_delete) == 0


def test_preview_changes(sample_events):
    """Test formatting changes for preview."""
    changes = SyncChanges(
        to_create=[sample_events['new']],
        to_update=[sample_events['modified']],
        to_delete=['ghi789']
    )

    sync = CalendarSync(client=None)
    preview = sync.preview_changes(changes)

    # Check preview contains key sections
    assert "CREATE (1 event)" in preview
    assert "New Event" in preview
    assert "UPDATE (1 event)" in preview
    assert "Modified Meeting" in preview
    assert "DELETE (1 event)" in preview
    assert "ghi789" in preview


def test_apply_changes_dry_run(sample_events):
    """Test dry run doesn't call API."""
    mock_client = Mock()
    changes = SyncChanges(
        to_create=[sample_events['new']],
        to_update=[sample_events['modified']],
        to_delete=['ghi789']
    )

    sync = CalendarSync(client=mock_client)
    summary = sync.apply_changes('test@example.com', changes, dry_run=True)

    # Verify no API calls made
    mock_client.create_event.assert_not_called()
    mock_client.update_event.assert_not_called()
    mock_client.delete_event.assert_not_called()

    # Verify summary
    assert summary['created'] == 1
    assert summary['updated'] == 1
    assert summary['deleted'] == 1


def test_apply_changes_real(sample_events):
    """Test real sync calls API."""
    mock_client = Mock()
    mock_client.create_event.return_value = 'new123'

    changes = SyncChanges(
        to_create=[sample_events['new']],
        to_update=[sample_events['modified']],
        to_delete=['ghi789']
    )

    sync = CalendarSync(client=mock_client)
    summary = sync.apply_changes('test@example.com', changes, dry_run=False)

    # Verify API calls made
    assert mock_client.create_event.call_count == 1
    assert mock_client.update_event.call_count == 1
    assert mock_client.delete_event.call_count == 1

    # Verify summary
    assert summary['created'] == 1
    assert summary['updated'] == 1
    assert summary['deleted'] == 1
