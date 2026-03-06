"""Calendar sync logic for detecting and applying changes."""
from dataclasses import dataclass
from typing import List
from gcal_fetch.models import Event


@dataclass
class SyncChanges:
    """Represents detected changes between markdown and calendar."""
    to_create: List[Event]   # Events in markdown without IDs
    to_update: List[Event]   # Events with IDs that differ from calendar
    to_delete: List[str]     # Event IDs in calendar but not in markdown


class CalendarSync:
    """Handles calendar synchronization logic."""

    def __init__(self, client):
        """
        Initialize sync handler.

        Args:
            client: CalendarClient instance (or None for testing)
        """
        self.client = client

    def detect_changes(
        self,
        markdown_events: List[Event],
        calendar_events: List[Event]
    ) -> SyncChanges:
        """
        Detect changes between markdown and calendar events.

        Args:
            markdown_events: Events parsed from markdown
            calendar_events: Events fetched from calendar

        Returns:
            SyncChanges object with lists of changes
        """
        # Build lookup maps
        markdown_by_id = {e.id: e for e in markdown_events if e.id}
        calendar_by_id = {e.id: e for e in calendar_events}

        # Detect CREATES (events without IDs)
        to_create = [e for e in markdown_events if e.id is None]

        # Detect UPDATES (events with IDs that differ)
        to_update = []
        for event_id, md_event in markdown_by_id.items():
            if event_id in calendar_by_id:
                cal_event = calendar_by_id[event_id]
                if not self._events_equal(md_event, cal_event):
                    to_update.append(md_event)

        # Detect DELETES (calendar IDs not in markdown)
        markdown_ids = set(markdown_by_id.keys())
        calendar_ids = set(calendar_by_id.keys())
        deleted_ids = calendar_ids - markdown_ids
        to_delete = list(deleted_ids)

        return SyncChanges(
            to_create=to_create,
            to_update=to_update,
            to_delete=to_delete
        )

    def _events_equal(self, e1: Event, e2: Event) -> bool:
        """
        Check if two events are equal (ignoring ID).

        Args:
            e1: First event
            e2: Second event

        Returns:
            True if events are equal
        """
        return (
            e1.title == e2.title and
            e1.start == e2.start and
            e1.end == e2.end and
            e1.location == e2.location and
            e1.description == e2.description and
            set(e1.attendees) == set(e2.attendees)  # Order-independent
        )
