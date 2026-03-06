"""Tests for markdown parser."""
import pytest
from datetime import datetime
from zoneinfo import ZoneInfo
from gcal_fetch.parser import parse_frontmatter, extract_event_id, parse_time_range, parse_event


def test_parse_frontmatter_success():
    """Test parsing valid YAML frontmatter."""
    markdown = """---
calendar_id: test@example.com
fetched_at: "2026-03-03T10:00:00-08:00"
date_range_start: "2026-03-03"
date_range_end: "2026-03-10"
timezone: America/Los_Angeles
---

# Some content
"""

    metadata = parse_frontmatter(markdown)

    assert metadata.calendar_id == "test@example.com"
    assert metadata.timezone == "America/Los_Angeles"
    assert metadata.start_date.year == 2026
    assert metadata.start_date.month == 3
    assert metadata.start_date.day == 3
    assert metadata.end_date.year == 2026
    assert metadata.end_date.month == 3
    assert metadata.end_date.day == 10


def test_parse_frontmatter_missing():
    """Test error on missing frontmatter."""
    markdown = "# No frontmatter here"

    with pytest.raises(ValueError, match="missing required frontmatter"):
        parse_frontmatter(markdown)


def test_parse_frontmatter_invalid_yaml():
    """Test error on invalid YAML syntax."""
    markdown = """---
calendar_id: test@example.com
fetched_at: "2026-03-03T10:00:00-08:00"
  invalid: indentation:
    - broken
date_range_start: "2026-03-03"
---
"""

    with pytest.raises(ValueError, match="Invalid YAML frontmatter"):
        parse_frontmatter(markdown)


def test_parse_frontmatter_missing_required_fields():
    """Test error on missing required fields."""
    markdown = """---
calendar_id: test@example.com
fetched_at: "2026-03-03T10:00:00-08:00"
---
"""

    with pytest.raises(ValueError, match="missing required fields"):
        parse_frontmatter(markdown)


def test_parse_frontmatter_invalid_fetched_at():
    """Test error on invalid fetched_at date format."""
    markdown = """---
calendar_id: test@example.com
fetched_at: "not-a-date"
date_range_start: "2026-03-03"
date_range_end: "2026-03-10"
timezone: America/Los_Angeles
---
"""

    with pytest.raises(ValueError, match="Invalid fetched_at format"):
        parse_frontmatter(markdown)


def test_parse_frontmatter_invalid_start_date():
    """Test error on invalid date_range_start format."""
    markdown = """---
calendar_id: test@example.com
fetched_at: "2026-03-03T10:00:00-08:00"
date_range_start: "03/03/2026"
date_range_end: "2026-03-10"
timezone: America/Los_Angeles
---
"""

    with pytest.raises(ValueError, match="Invalid date_range_start format"):
        parse_frontmatter(markdown)


def test_parse_frontmatter_invalid_end_date():
    """Test error on invalid date_range_end format."""
    markdown = """---
calendar_id: test@example.com
fetched_at: "2026-03-03T10:00:00-08:00"
date_range_start: "2026-03-03"
date_range_end: "2026-13-45"
timezone: America/Los_Angeles
---
"""

    with pytest.raises(ValueError, match="Invalid date_range_end format"):
        parse_frontmatter(markdown)


def test_extract_event_id_present():
    """Test extracting event ID from comment."""
    section = """### Team Meeting
<!-- event-id: abc123xyz -->
- **Time:** 9:00 AM - 10:00 AM
"""

    event_id = extract_event_id(section)
    assert event_id == "abc123xyz"


def test_extract_event_id_missing():
    """Test when no event ID present (new event)."""
    section = """### New Meeting
- **Time:** 9:00 AM - 10:00 AM
"""

    event_id = extract_event_id(section)
    assert event_id is None


def test_parse_time_range_success():
    """Test parsing time range."""
    time_str = "9:00 AM - 10:30 AM"
    date = datetime(2026, 3, 3)
    timezone = "America/Los_Angeles"

    start, end = parse_time_range(time_str, date, timezone)

    assert start.year == 2026
    assert start.month == 3
    assert start.day == 3
    assert start.hour == 9
    assert start.minute == 0
    assert end.hour == 10
    assert end.minute == 30
    assert str(start.tzinfo) == "America/Los_Angeles"


def test_parse_time_range_all_day():
    """Test parsing all-day event."""
    time_str = "All day"
    date = datetime(2026, 3, 3)
    timezone = "America/Los_Angeles"

    start, end = parse_time_range(time_str, date, timezone)

    # All-day events: start at midnight, end at next day midnight
    assert start.hour == 0
    assert start.minute == 0
    assert end.day == 4  # Next day
    assert end.hour == 0
    assert end.minute == 0


def test_parse_event_full():
    """Test parsing event with all fields."""
    event_section = """### Team Meeting
<!-- event-id: abc123 -->
- **Time:** 9:00 AM - 10:00 AM
- **Location:** Conference Room A
- **Attendees:** alice@example.com, bob@example.com
- **Description:**
  Discuss project status
  Review roadmap
"""
    date = datetime(2026, 3, 3)
    timezone = "America/Los_Angeles"

    event = parse_event(event_section, date, timezone)

    assert event.id == "abc123"
    assert event.title == "Team Meeting"
    assert event.start.hour == 9
    assert event.end.hour == 10
    assert event.location == "Conference Room A"
    assert event.attendees == ["alice@example.com", "bob@example.com"]
    assert "Discuss project status" in event.description
    assert "Review roadmap" in event.description


def test_parse_event_minimal():
    """Test parsing event with only required fields."""
    event_section = """### Quick Sync
- **Time:** 2:00 PM - 2:30 PM
"""
    date = datetime(2026, 3, 3)
    timezone = "America/Los_Angeles"

    event = parse_event(event_section, date, timezone)

    assert event.id is None
    assert event.title == "Quick Sync"
    assert event.start.hour == 14
    assert event.end.minute == 30
    assert event.location is None
    assert event.attendees == []
    assert event.description is None


def test_parse_markdown_full():
    """Test parsing full markdown file."""
    from pathlib import Path
    from gcal_fetch.parser import parse_markdown

    # Use the sample fixture
    fixture_path = Path("/Users/ss/development/gcal-skill/tests/fixtures/sample_calendar.md")
    markdown = fixture_path.read_text()

    metadata, events = parse_markdown(markdown)

    # Verify metadata
    assert metadata.calendar_id == "test@example.com"
    assert metadata.timezone == "America/Los_Angeles"

    # Verify events
    assert len(events) == 3

    # Event 1: Team Standup
    event1 = events[0]
    assert event1.id == "abc123"
    assert event1.title == "Team Standup"
    assert event1.start.day == 3
    assert event1.location == "Zoom"
    assert len(event1.attendees) == 2

    # Event 2: Code Review
    event2 = events[1]
    assert event2.id == "def456"
    assert event2.title == "Code Review"

    # Event 3: New Event (no ID)
    event3 = events[2]
    assert event3.id is None
    assert event3.title == "New Event Without ID"
