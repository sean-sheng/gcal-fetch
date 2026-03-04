"""Utility functions for date/time formatting."""
from datetime import datetime, date
from typing import Tuple


def format_time(dt: datetime) -> str:
    """
    Format datetime as "10:00 AM" or "All day" for all-day events.

    Args:
        dt: Datetime to format

    Returns:
        Formatted time string
    """
    # Check if this is an all-day event (has no time component)
    if isinstance(dt, date) and not isinstance(dt, datetime):
        return "All day"

    # Check if time is midnight (likely all-day event)
    if dt.hour == 0 and dt.minute == 0:
        return "All day"

    return dt.strftime("%-I:%M %p")  # e.g., "9:30 AM"


def format_time_range(start: datetime, end: datetime) -> str:
    """
    Format time range as "10:00 AM - 11:00 AM" or "All day".

    Args:
        start: Start datetime
        end: End datetime

    Returns:
        Formatted time range string
    """
    start_str = format_time(start)
    end_str = format_time(end)

    if start_str == "All day":
        return "All day"

    return f"{start_str} - {end_str}"


def format_date(dt: datetime) -> str:
    """
    Format date as "2026-03-15 (Saturday)".

    Args:
        dt: Datetime to format

    Returns:
        Formatted date string
    """
    return dt.strftime("%Y-%m-%d (%A)")


def format_date_range(start: datetime, end: datetime) -> str:
    """
    Format date range as "March 3, 2026 - April 2, 2026".

    Args:
        start: Start datetime
        end: End datetime

    Returns:
        Formatted date range string
    """
    return f"{start.strftime('%B %-d, %Y')} - {end.strftime('%B %-d, %Y')}"
