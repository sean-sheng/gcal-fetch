"""Command-line interface for gcal-fetch."""
import argparse
import sys
from pathlib import Path
from datetime import datetime, timedelta

from gcal_fetch.auth import get_access_token, get_quota_project, AuthenticationError
from gcal_fetch.google_api import CalendarClient
from gcal_fetch.models import Event
from gcal_fetch.converter import events_to_markdown


def gcal_fetch_main():
    """Entry point for gcal-fetch command."""
    parser = argparse.ArgumentParser(
        description='Fetch Google Calendar events to Markdown'
    )
    parser.add_argument(
        'calendar_id',
        help='Calendar ID (e.g., user@gmail.com)'
    )
    parser.add_argument(
        '--output',
        default='calendar.md',
        help='Output markdown file (default: calendar.md)'
    )
    parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='Number of days to fetch (default: 30)'
    )
    parser.add_argument(
        '--timezone',
        default='America/Los_Angeles',
        help='Timezone (default: America/Los_Angeles)'
    )

    args = parser.parse_args()

    try:
        # Step 1: Authenticate
        print("Authenticating...")
        token = get_access_token()
        quota_project = get_quota_project()
        print("✓ Authentication successful")

        # Step 2: Calculate date range
        start_date = datetime.now()
        end_date = start_date + timedelta(days=args.days)

        # Step 3: Fetch events
        print(f"\nFetching events from {args.calendar_id}...")
        print(f"Date range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")

        client = CalendarClient(token, quota_project)
        api_events = client.list_events(
            args.calendar_id,
            start_date,
            end_date,
            args.timezone
        )

        events = [Event.from_api_response(e) for e in api_events]
        print(f"✓ Fetched {len(events)} events")

        # Step 4: Convert to markdown
        print("\nConverting to Markdown...")
        markdown = events_to_markdown(
            events,
            args.calendar_id,
            start_date,
            end_date,
            args.timezone
        )
        print("✓ Conversion complete")

        # Step 5: Write to file
        print(f"\nWriting to {args.output}...")
        Path(args.output).write_text(markdown)

        print(f"\n✓ Success! Calendar written to: {args.output}")
        print(f"\nTo view: cat {args.output}")

        return 0

    except AuthenticationError as e:
        print(f"\n✗ Authentication Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def gcal_sync_main():
    """Entry point for gcal-sync command."""
    parser = argparse.ArgumentParser(
        description='Sync markdown changes back to Google Calendar'
    )
    parser.add_argument(
        'calendar_id',
        help='Calendar ID (e.g., user@gmail.com)'
    )
    parser.add_argument(
        'markdown_file',
        help='Markdown file to sync'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview changes without applying'
    )
    parser.add_argument(
        '--yes',
        action='store_true',
        help='Skip confirmation prompt'
    )

    args = parser.parse_args()

    try:
        # Step 1: Authenticate
        print("Authenticating...")
        token = get_access_token()
        quota_project = get_quota_project()
        print("✓ Authentication successful")

        client = CalendarClient(token, quota_project)

        # Step 2: Parse markdown
        print(f"\nReading {args.markdown_file}...")
        markdown_path = Path(args.markdown_file)

        if not markdown_path.exists():
            raise FileNotFoundError(f"File not found: {args.markdown_file}")

        markdown = markdown_path.read_text()

        from gcal_fetch.parser import parse_markdown
        metadata, markdown_events = parse_markdown(markdown)
        print(f"✓ Parsed {len(markdown_events)} events from markdown")

        # Verify calendar_id matches
        if metadata.calendar_id != args.calendar_id:
            raise ValueError(
                f"Calendar ID mismatch:\n"
                f"  File has: {metadata.calendar_id}\n"
                f"  Command has: {args.calendar_id}\n"
                f"Use: gcal-sync {metadata.calendar_id} {args.markdown_file}"
            )

        # Step 3: Fetch current calendar state
        print(f"\nFetching current calendar state...")
        api_events = client.list_events(
            args.calendar_id,
            metadata.start_date,
            metadata.end_date,
            metadata.timezone
        )
        calendar_events = [Event.from_api_response(e) for e in api_events]
        print(f"✓ Fetched {len(calendar_events)} events from calendar")

        # Step 4: Detect changes
        print("\nDetecting changes...")
        from gcal_fetch.sync import CalendarSync
        sync = CalendarSync(client)
        changes = sync.detect_changes(markdown_events, calendar_events)

        # Step 5: Preview changes
        preview = sync.preview_changes(changes)
        print("\n" + preview)

        # Check if there are any changes
        has_changes = (
            len(changes.to_create) > 0 or
            len(changes.to_update) > 0 or
            len(changes.to_delete) > 0
        )

        if not has_changes:
            print("\n✓ Calendar is already in sync!")
            return 0

        if args.dry_run:
            print("\n[DRY RUN - No changes applied]")
            return 0

        # Step 6: Confirm
        if not args.yes:
            response = input("\nApply these changes? [y/N] ")
            if response.lower() != 'y':
                print("Cancelled.")
                return 0

        # Step 7: Apply changes
        print("\nApplying changes...")
        summary = sync.apply_changes(args.calendar_id, changes, dry_run=False)

        print(f"\n✓ Success! Changes applied:")
        print(f"  Created: {summary['created']} event(s)")
        print(f"  Updated: {summary['updated']} event(s)")
        print(f"  Deleted: {summary['deleted']} event(s)")

        return 0

    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        return 1
    except AuthenticationError as e:
        print(f"\n✗ Authentication Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(gcal_fetch_main())
