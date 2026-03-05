"""Parse Markdown calendar files back to Event objects."""
import re
import yaml
from datetime import datetime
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
