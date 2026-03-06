# Google Calendar Skill

A powerful tool to fetch Google Calendar events to Markdown and sync changes back to your calendar. Perfect for managing your calendar with your favorite text editor and integrating with Claude Code workflows.

## Features

- **Fetch to Markdown**: Download calendar events as readable, editable Markdown files
- **Bidirectional Sync**: Edit events in Markdown and sync changes back to Google Calendar
- **Smart Change Detection**: Automatically detects creates, updates, and deletes
- **Safe by Default**: Preview changes with `--dry-run` and confirmation prompts
- **Event ID Tracking**: Uses HTML comments to track events across edits
- **Rich Metadata**: Preserves event IDs, locations, attendees, descriptions
- **Timezone Support**: Full timezone handling for accurate event times

## Installation

### Prerequisites
- Python 3.10 or higher
- Google Cloud CLI (`gcloud`)
- A Google account with calendar access

### Install from Source

```bash
# Clone the repository
cd /Users/ss/development/gcal-skill

# Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -e .

# Or install with dev dependencies for testing
pip install -e ".[dev]"
```

This installs two commands:
- `gcal-fetch`: Fetch events from calendar to Markdown
- `gcal-sync`: Sync Markdown changes back to calendar

## Authentication Setup

The Google Calendar API requires both authentication AND a quota project. Follow these steps carefully:

### Step 1: Authenticate with Calendar Scopes

```bash
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/calendar
```

This will:
1. Open your browser for Google authentication
2. Request Calendar API access permissions
3. Store credentials at `~/.config/gcloud/application_default_credentials.json`

### Step 2: Set Up Quota Project

You need a Google Cloud project with Calendar API enabled:

```bash
# Create a new project (or use an existing one)
gcloud projects create my-calendar-project --name="Calendar Tools"

# Set as quota project
gcloud auth application-default set-quota-project my-calendar-project

# Enable Calendar API for the project
gcloud services enable calendar-json.googleapis.com --project=my-calendar-project
```

**Important Notes:**
- You need `serviceusage.services.use` permission on the project
- The Calendar API has a free tier (sufficient for most users)
- The quota project is used for API request billing/quota tracking

### Verify Authentication

```bash
# Check you're authenticated
gcloud auth list

# Verify quota project is set
cat ~/.config/gcloud/application_default_credentials.json | grep quota_project_id
```

## Usage

### gcal-fetch: Download Events to Markdown

Fetch events from your calendar and save as Markdown:

```bash
# Basic usage - fetch 30 days (default)
gcal-fetch your-email@gmail.com --output calendar.md

# Fetch specific number of days
gcal-fetch your-email@gmail.com --output calendar.md --days 7

# Specify timezone
gcal-fetch your-email@gmail.com --output calendar.md --timezone America/New_York

# Fetch from a specific calendar (use calendar ID)
gcal-fetch "team-calendar@group.calendar.google.com" --output team.md
```

**Command Options:**
- `calendar_id`: Your Google Calendar ID (usually your email)
- `--output FILE`: Output Markdown file (default: calendar.md)
- `--days N`: Number of days to fetch forward (default: 30)
- `--timezone TZ`: Timezone for event times (default: America/Los_Angeles)

### gcal-sync: Sync Markdown Changes to Calendar

After editing events in Markdown, sync changes back:

```bash
# Preview changes without applying (safe to run)
gcal-sync your-email@gmail.com calendar.md --dry-run

# Apply changes with confirmation prompt
gcal-sync your-email@gmail.com calendar.md

# Apply changes without confirmation (use with caution)
gcal-sync your-email@gmail.com calendar.md --yes
```

**Command Options:**
- `calendar_id`: Your Google Calendar ID (must match the Markdown file)
- `markdown_file`: Path to the Markdown file to sync
- `--dry-run`: Preview changes without applying (highly recommended first)
- `--yes`: Skip confirmation prompt (use carefully)

**Sync Behavior:**
- **CREATE**: Events without IDs (you added) are created in calendar
- **UPDATE**: Events with IDs that differ from calendar are updated
- **DELETE**: Events removed from Markdown are deleted from calendar

**Safety Features:**
1. Calendar ID must match the file's metadata
2. Preview shows all changes before applying
3. Confirmation prompt (unless `--yes` specified)
4. `--dry-run` mode for safe testing

## Markdown Format

The tool generates Markdown with frontmatter and structured event sections:

```markdown
---
calendar_id: your-email@gmail.com
fetched_at: 2026-03-05T10:30:00
date_range_start: 2026-03-05
date_range_end: 2026-04-04
timezone: America/Los_Angeles
---

# Calendar: your-email@gmail.com
**Range:** Mar 05, 2026 - Apr 04, 2026
**Timezone:** America/Los_Angeles

---

## Wednesday, March 05, 2026

### Team Standup
<!-- event-id: abc123def456 -->
- **Time:** 9:00 AM - 9:30 AM
- **Location:** Conference Room A
- **Attendees:** alice@example.com, bob@example.com
- **Description:**
  Daily team sync
  Agenda: Sprint progress, blockers

### Lunch with Client
<!-- event-id: xyz789abc012 -->
- **Time:** 12:00 PM - 1:00 PM
- **Location:** Downtown Cafe

---

## Thursday, March 06, 2026

### Project Planning
<!-- event-id: def456ghi789 -->
- **Time:** 2:00 PM - 3:30 PM
- **Description:**
  Q2 planning session

---
```

**Key Components:**

1. **Frontmatter** (YAML): Metadata for sync tracking
   - `calendar_id`: Calendar identifier
   - `fetched_at`: When events were fetched
   - `date_range_start/end`: Date range covered
   - `timezone`: Timezone used

2. **Event ID Comments**: `<!-- event-id: ... -->`
   - DO NOT modify these - they track events for sync
   - Remove the comment to create a new event from an existing one
   - Removing an event with ID will delete it on sync

3. **Event Fields**:
   - **Title** (required): H3 heading
   - **Time** (required): Time range
   - **Location** (optional): Event location
   - **Attendees** (optional): Comma-separated emails
   - **Description** (optional): Multi-line text

## Examples

### Example 1: Weekly Planning Workflow

```bash
# Monday: Fetch this week's events
gcal-fetch me@gmail.com --output week.md --days 7

# Edit week.md in your favorite editor
# - Move meetings around
# - Add new events
# - Update descriptions

# Preview changes
gcal-sync me@gmail.com week.md --dry-run

# Apply if looks good
gcal-sync me@gmail.com week.md
```

### Example 2: Team Calendar Management

```bash
# Fetch team calendar
gcal-fetch "team@group.calendar.google.com" --output team-cal.md --days 14

# Review and edit events
vim team-cal.md

# Sync changes
gcal-sync "team@group.calendar.google.com" team-cal.md --dry-run
gcal-sync "team@group.calendar.google.com" team-cal.md
```

### Example 3: Creating New Events

Edit your Markdown file to add events WITHOUT event ID comments:

```markdown
### New Project Kickoff
- **Time:** 10:00 AM - 11:00 AM
- **Location:** Room 301
- **Attendees:** team@example.com
- **Description:**
  Initial planning for Q2 project
```

Then sync:
```bash
gcal-sync me@gmail.com calendar.md --dry-run  # Review
gcal-sync me@gmail.com calendar.md            # Create event
```

## Troubleshooting

### "Access denied to calendar"

**Cause:** Missing authentication or calendar permissions

**Solutions:**
1. Verify you're authenticated:
   ```bash
   gcloud auth list
   ```
2. Check quota project is set:
   ```bash
   cat ~/.config/gcloud/application_default_credentials.json | grep quota_project_id
   ```
3. Re-authenticate with correct scopes:
   ```bash
   gcloud auth application-default login \
     --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/calendar
   ```

### "requires a quota project"

**Cause:** Quota project not configured in credentials

**Solutions:**
```bash
# Set quota project
gcloud auth application-default set-quota-project YOUR_PROJECT_ID

# Verify Calendar API is enabled
gcloud services enable calendar-json.googleapis.com --project=YOUR_PROJECT_ID
```

### "Command not found: gcal-fetch"

**Cause:** Python scripts directory not in PATH

**Solutions:**

1. **Add to PATH** (recommended):
   ```bash
   # For macOS/Linux (add to ~/.bashrc or ~/.zshrc)
   export PATH="$HOME/Library/Python/3.14/bin:$PATH"

   # For Linux
   export PATH="$HOME/.local/bin:$PATH"
   ```

2. **Use virtual environment**:
   ```bash
   cd /Users/ss/development/gcal-skill
   source venv/bin/activate
   gcal-fetch --help  # Now available
   ```

3. **Use full path**:
   ```bash
   ~/Library/Python/3.14/bin/gcal-fetch --help
   ```

### "Calendar ID mismatch"

**Cause:** Trying to sync with wrong calendar

**Solution:**
The Markdown file's frontmatter specifies which calendar it belongs to. Use the correct calendar ID:
```bash
# Check the calendar_id in the frontmatter
head -10 calendar.md

# Use that calendar ID
gcal-sync correct-calendar@gmail.com calendar.md
```

### "File not found" when syncing

**Cause:** Markdown file path is incorrect

**Solution:**
```bash
# Use absolute path
gcal-sync me@gmail.com /full/path/to/calendar.md

# Or change to directory first
cd /path/to/directory
gcal-sync me@gmail.com calendar.md
```

### Time parsing errors

**Cause:** Invalid time format in Markdown

**Solution:**
Use these formats for event times:
- `9:00 AM - 10:30 AM`
- `2:00 PM - 3:00 PM`
- `9:00 AM - 12:00 PM`

Avoid:
- `9am - 10:30am` (missing space)
- `14:00 - 15:00` (use 12-hour format with AM/PM)
- `9-10` (missing AM/PM)

## Development and Testing

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_parser.py

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=gcal_fetch --cov-report=html
```

### Project Structure

```
gcal-skill/
├── gcal_fetch/           # Main package
│   ├── __init__.py
│   ├── auth.py           # Authentication logic
│   ├── cli.py            # CLI entry points
│   ├── converter.py      # Events to Markdown
│   ├── google_api.py     # Calendar API client
│   ├── models.py         # Event data models
│   ├── parser.py         # Markdown to Events
│   ├── sync.py           # Sync logic
│   └── utils.py          # Helper functions
├── tests/                # Test suite
│   ├── unit/             # Unit tests
│   └── fixtures/         # Test data
├── pyproject.toml        # Project metadata
└── README.md             # This file
```

### Running from Source

```bash
# Without installing
python3 -m gcal_fetch.cli --help
python3 -m gcal_fetch.sync --help

# Or use entry points after install
gcal-fetch --help
gcal-sync --help
```

## Contributing

This project is part of the Google Drive Skills suite for Claude Code.

### Key Design Principles

1. **Safety First**: Always preview changes, require confirmation
2. **Idempotent**: Running the same sync twice should be safe
3. **Transparent**: Clear preview of all changes before applying
4. **Markdown-Friendly**: Human-readable, easy to edit
5. **Timezone Aware**: Proper handling of time zones

## License

MIT License

## Related Projects

- [gdrive-skills](https://github.com/yourusername/gdrive-skills): Full Google Drive integration suite
- Part of Claude Code skill ecosystem
