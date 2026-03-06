"""Parse Markdown calendar files back to Event objects."""
import re
import yaml
from datetime import datetime, timedelta
from typing import Tuple, List
from zoneinfo import ZoneInfo
from dateutil import parser as dateutil_parser

from gcal_fetch.models import CalendarMetadata, Event


def parse_frontmatter(markdown: str) -> CalendarMetadata:
    """
    Extract and parse YAML frontmatter from markdown.

    Args:
        markdown: Markdown content with frontmatter

    Returns:
        CalendarMetadata object

    Raises:
        ValueError: If frontmatter is missing or invalid
    """
    # Extract frontmatter between --- markers
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', markdown, re.DOTALL)

    if not match:
        raise ValueError(
            "Markdown file missing required frontmatter. "
            "Expected:\n---\ncalendar_id: ...\n..."
        )

    frontmatter_str = match.group(1)

    try:
        data = yaml.safe_load(frontmatter_str)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML frontmatter: {e}")

    # Validate required fields
    required = ['calendar_id', 'fetched_at', 'date_range_start', 'date_range_end', 'timezone']
    missing = [f for f in required if f not in data]
    if missing:
        raise ValueError(f"Frontmatter missing required fields: {', '.join(missing)}")

    # Parse dates
    try:
        fetched_at = dateutil_parser.isoparse(data['fetched_at'])
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid fetched_at format: {data['fetched_at']}. Expected ISO 8601 format.")

    try:
        start_date = datetime.strptime(data['date_range_start'], '%Y-%m-%d')
    except ValueError:
        raise ValueError(f"Invalid date_range_start format: {data['date_range_start']}. Expected YYYY-MM-DD format.")

    try:
        end_date = datetime.strptime(data['date_range_end'], '%Y-%m-%d')
    except ValueError:
        raise ValueError(f"Invalid date_range_end format: {data['date_range_end']}. Expected YYYY-MM-DD format.")

    return CalendarMetadata(
        calendar_id=data['calendar_id'],
        fetched_at=fetched_at,
        start_date=start_date,
        end_date=end_date,
        timezone=data['timezone']
    )


def extract_event_id(event_section: str) -> str | None:
    """
    Extract event ID from HTML comment in event section.

    Args:
        event_section: Markdown event section text

    Returns:
        Event ID string or None if not found
    """
    match = re.search(r'<!-- event-id: ([a-zA-Z0-9_-]+) -->', event_section)

    if match:
        return match.group(1)

    return None


def parse_time_range(time_str: str, date: datetime, timezone: str) -> Tuple[datetime, datetime]:
    """
    Parse time range string into start and end datetimes.

    Args:
        time_str: Time range like "9:00 AM - 10:30 AM" or "All day"
        date: Date for the event
        timezone: Timezone string

    Returns:
        Tuple of (start_datetime, end_datetime)

    Raises:
        ValueError: If time format is invalid
    """
    tz = ZoneInfo(timezone)

    # Handle all-day events
    if time_str.strip() == "All day":
        start = datetime.combine(date.date(), datetime.min.time()).replace(tzinfo=tz)
        end = datetime.combine(date.date(), datetime.min.time()).replace(tzinfo=tz) + timedelta(days=1)
        return start, end

    # Parse time range "HH:MM AM - HH:MM PM"
    match = re.match(r'(\d{1,2}:\d{2}\s*[AP]M)\s*-\s*(\d{1,2}:\d{2}\s*[AP]M)', time_str, re.IGNORECASE)

    if not match:
        raise ValueError(
            f"Invalid time format: {time_str!r}. "
            "Expected format: '10:00 AM - 11:00 AM'"
        )

    start_str = match.group(1).strip()
    end_str = match.group(2).strip()

    # Parse times
    try:
        start_time = datetime.strptime(start_str, "%I:%M %p").time()
        end_time = datetime.strptime(end_str, "%I:%M %p").time()
    except ValueError as e:
        raise ValueError(f"Failed to parse time: {e}")

    # Combine with date and timezone
    start = datetime.combine(date.date(), start_time).replace(tzinfo=tz)
    end = datetime.combine(date.date(), end_time).replace(tzinfo=tz)

    return start, end


def parse_event(event_section: str, date: datetime, timezone: str) -> Event:
    """
    Parse a single event section into an Event object.

    Args:
        event_section: Markdown text for one event
        date: Date for the event
        timezone: Timezone string

    Returns:
        Event object

    Raises:
        ValueError: If required fields are missing or invalid
    """
    lines = event_section.strip().split('\n')

    # Extract title (first line, should be ### Title)
    title_match = re.match(r'^###\s+(.+)$', lines[0])
    if not title_match:
        raise ValueError(f"Event section must start with '### Title'. Got: {lines[0]}")

    title = title_match.group(1).strip()

    # Extract event ID
    event_id = extract_event_id(event_section)

    # Parse fields
    time_str = None
    location = None
    attendees = []
    description_lines = []
    in_description = False

    for line in lines[1:]:
        line = line.strip()

        if not line or line.startswith('<!--'):
            continue

        # Time field (required)
        if line.startswith('- **Time:**'):
            time_str = line.replace('- **Time:**', '').strip()
            in_description = False

        # Location field (optional)
        elif line.startswith('- **Location:**'):
            location = line.replace('- **Location:**', '').strip()
            in_description = False

        # Attendees field (optional)
        elif line.startswith('- **Attendees:**'):
            attendees_str = line.replace('- **Attendees:**', '').strip()
            attendees = [email.strip() for email in attendees_str.split(',') if email.strip()]
            in_description = False

        # Description field (optional, can be multi-line)
        elif line.startswith('- **Description:**'):
            in_description = True

        # Description content (indented)
        elif in_description:
            # Remove leading spaces (markdown indentation)
            desc_line = line.lstrip()
            description_lines.append(desc_line)

    # Validate required fields
    if not time_str:
        raise ValueError(f"Event '{title}' missing required Time field")

    # Parse time range
    start, end = parse_time_range(time_str, date, timezone)

    # Build description
    description = '\n'.join(description_lines) if description_lines else None

    return Event(
        id=event_id,
        title=title,
        start=start,
        end=end,
        location=location,
        description=description,
        attendees=attendees
    )


def parse_markdown(markdown: str) -> Tuple[CalendarMetadata, List[Event]]:
    """
    Parse complete markdown file into metadata and events.

    Args:
        markdown: Complete markdown content

    Returns:
        Tuple of (CalendarMetadata, List[Event])

    Raises:
        ValueError: If markdown format is invalid
    """
    # Parse frontmatter
    metadata = parse_frontmatter(markdown)

    # Split markdown into sections by date headers (## YYYY-MM-DD)
    date_sections = re.split(r'^## (\d{4}-\d{2}-\d{2})', markdown, flags=re.MULTILINE)

    events = []

    # Process sections (skip first element which is frontmatter + header)
    for i in range(1, len(date_sections), 2):
        if i + 1 >= len(date_sections):
            break

        date_str = date_sections[i]
        section_content = date_sections[i + 1]

        # Parse date
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            continue  # Skip invalid date headers

        # Split section into individual events (### Title)
        event_sections = re.split(r'^###\s+', section_content, flags=re.MULTILINE)

        # Skip first element (content before first event)
        for event_text in event_sections[1:]:
            event_text = '### ' + event_text.strip()

            if not event_text or event_text == '### ':
                continue

            try:
                event = parse_event(event_text, date, metadata.timezone)
                events.append(event)
            except ValueError as e:
                # Skip malformed events but continue parsing
                print(f"Warning: Skipping event - {e}")
                continue

    return metadata, events
