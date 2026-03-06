"""Calendar sync logic for detecting and applying changes."""
from dataclasses import dataclass
from typing import List, Dict
from gcal_fetch.models import Event
from gcal_fetch.utils import format_time_range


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

    def preview_changes(self, changes: SyncChanges) -> str:
        """
        Format changes as human-readable preview.

        Args:
            changes: SyncChanges object

        Returns:
            Formatted preview string
        """
        lines = ["Changes to apply:\n"]

        # Show creates
        if changes.to_create:
            lines.append(f"CREATE ({len(changes.to_create)} event{'s' if len(changes.to_create) != 1 else ''}):")
            for event in changes.to_create:
                time_str = format_time_range(event.start, event.end)
                lines.append(f"  - {event.title} ({time_str})")
            lines.append("")

        # Show updates
        if changes.to_update:
            lines.append(f"UPDATE ({len(changes.to_update)} event{'s' if len(changes.to_update) != 1 else ''}):")
            for event in changes.to_update:
                time_str = format_time_range(event.start, event.end)
                lines.append(f"  - {event.title} ({time_str})")
            lines.append("")

        # Show deletes
        if changes.to_delete:
            lines.append(f"DELETE ({len(changes.to_delete)} event{'s' if len(changes.to_delete) != 1 else ''}):")
            for event_id in changes.to_delete:
                lines.append(f"  - Event ID: {event_id}")
            lines.append("")

        # If no changes
        if not (changes.to_create or changes.to_update or changes.to_delete):
            lines.append("No changes detected. Calendar is in sync.")

        return "\n".join(lines)

    def apply_changes(
        self,
        calendar_id: str,
        changes: SyncChanges,
        dry_run: bool = False
    ) -> Dict[str, int]:
        """
        Apply changes to calendar.

        Args:
            calendar_id: Target calendar ID
            changes: Changes to apply
            dry_run: If True, don't actually modify calendar

        Returns:
            Summary dict: {'created': N, 'updated': M, 'deleted': K}
        """
        summary = {
            'created': len(changes.to_create),
            'updated': len(changes.to_update),
            'deleted': len(changes.to_delete)
        }

        if dry_run:
            return summary

        # Apply creates
        for event in changes.to_create:
            self.client.create_event(calendar_id, event.to_api_format())

        # Apply updates
        for event in changes.to_update:
            self.client.update_event(calendar_id, event.id, event.to_api_format())

        # Apply deletes
        for event_id in changes.to_delete:
            self.client.delete_event(calendar_id, event_id)

        return summary
