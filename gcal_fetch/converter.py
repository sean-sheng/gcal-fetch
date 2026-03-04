"""Convert calendar events to Markdown format."""
from datetime import datetime
from typing import List
from collections import defaultdict

from gcal_fetch.models import Event
from gcal_fetch.utils import format_time_range, format_date, format_date_range


def events_to_markdown(
    events: List[Event],
    calendar_id: str,
    start_date: datetime,
    end_date: datetime,
    timezone: str
) -> str:
    """
    Convert events to Markdown format.

    Groups events by date, formats as readable markdown with
    event IDs embedded in HTML comments for sync tracking.

    Args:
        events: List of Event objects
        calendar_id: Calendar ID for frontmatter
        start_date: Start of fetched range
        end_date: End of fetched range
        timezone: Timezone string

    Returns:
        Formatted Markdown string
    """
    # Generate frontmatter
    frontmatter = f"""---
calendar_id: {calendar_id}
fetched_at: {datetime.now().isoformat()}
date_range_start: {start_date.strftime('%Y-%m-%d')}
date_range_end: {end_date.strftime('%Y-%m-%d')}
timezone: {timezone}
---

"""

    # Generate header
    header = f"""# Calendar: {calendar_id}
**Range:** {format_date_range(start_date, end_date)}
**Timezone:** {timezone}

---

"""

    # Group events by date
    events_by_date = defaultdict(list)
    for event in events:
        date_key = event.start.strftime('%Y-%m-%d')
        events_by_date[date_key].append(event)

    # Generate markdown sections
    sections = []

    # Sort dates
    sorted_dates = sorted(events_by_date.keys())

    for date_str in sorted_dates:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        day_events = events_by_date[date_str]

        # Date header
        section = f"## {format_date(date_obj)}\n\n"

        # Events for this day
        for event in day_events:
            section += format_event(event)
            section += "\n"

        section += "---\n"
        sections.append(section)

    # If no events, add a note
    if not sections:
        sections.append("## No events scheduled\n\n---\n")

    return frontmatter + header + "\n".join(sections)


def format_event(event: Event) -> str:
    """
    Format a single event as markdown.

    Args:
        event: Event to format

    Returns:
        Markdown string for event
    """
    lines = []

    # Title
    lines.append(f"### {event.title}")

    # Event ID comment
    if event.id:
        lines.append(f"<!-- event-id: {event.id} -->")

    # Time
    time_str = format_time_range(event.start, event.end)
    lines.append(f"- **Time:** {time_str}")

    # Location (optional)
    if event.location:
        lines.append(f"- **Location:** {event.location}")

    # Attendees (optional)
    if event.attendees:
        attendees_str = ", ".join(event.attendees)
        lines.append(f"- **Attendees:** {attendees_str}")

    # Description (optional)
    if event.description:
        lines.append(f"- **Description:**")
        # Indent description lines
        desc_lines = event.description.split('\n')
        for desc_line in desc_lines:
            lines.append(f"  {desc_line}")

    return "\n".join(lines) + "\n"
