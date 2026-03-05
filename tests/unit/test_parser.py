"""Tests for markdown parser."""
import pytest
from datetime import datetime
from gcal_fetch.parser import parse_frontmatter, extract_event_id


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
