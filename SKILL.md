---
name: gcal
description: Fetch and sync Google Calendar events via Markdown. Use when user mentions calendar, schedule, meetings, or wants to manage events.
---

# Google Calendar Skill

Fetch Google Calendar events to Markdown, edit them, and sync changes back to Google Calendar.

## When to Use This Tool

Use this skill when the user:
- Mentions "calendar", "schedule", "meetings", "events"
- Asks "what's on my calendar?"
- Wants to view, add, modify, or delete calendar events
- Asks to "optimize my calendar" or "reorganize my schedule"
- Provides a Google Calendar URL

## Available Commands

### gcal-fetch - Fetch Calendar to Markdown

Fetch events from Google Calendar and convert to editable Markdown format.

**Usage:**
```bash
gcal-fetch <calendar-id> [--output FILE] [--days N] [--timezone TZ]
```

**Arguments:**
- `calendar-id`: Calendar email (e.g., user@gmail.com)
- `--output`: Output markdown file (default: calendar.md)
- `--days`: Number of days to fetch (default: 30)
- `--timezone`: Timezone (default: America/Los_Angeles)

**Example:**
```bash
gcal-fetch sean.sheng@unity3d.com --output calendar.md --days 7
```

### gcal-sync - Sync Markdown Changes to Calendar

Parse edited markdown and sync changes back to Google Calendar.

**Usage:**
```bash
gcal-sync <calendar-id> <markdown-file> [--dry-run] [--yes]
```

**Arguments:**
- `calendar-id`: Calendar email
- `markdown-file`: Edited markdown file
- `--dry-run`: Preview changes without applying
- `--yes`: Skip confirmation prompt

**Example:**
```bash
# Preview changes
gcal-sync sean.sheng@unity3d.com calendar.md --dry-run

# Apply changes
gcal-sync sean.sheng@unity3d.com calendar.md --yes
```

## Typical Workflows

### Workflow 1: View Calendar

User: "What's on my calendar this week?"

```bash
# Fetch calendar
gcal-fetch user@gmail.com --output calendar.md --days 7

# Read the file
cat calendar.md
```

Then summarize the events for the user.

### Workflow 2: Optimize Calendar

User: "Optimize my calendar for next week"

Steps:
1. Fetch calendar:
   ```bash
   gcal-fetch user@gmail.com --output calendar.md --days 7
   ```

2. Read and analyze the markdown file

3. Discuss optimization strategy with user:
   - "I see 3 back-to-back meetings on Tuesday. Would you like me to add breaks?"
   - "Thursday has no meetings. Should we move some there?"

4. Edit calendar.md (add breaks, reschedule events)

5. Preview changes:
   ```bash
   gcal-sync user@gmail.com calendar.md --dry-run
   ```

6. Show preview to user and ask for approval

7. Apply changes:
   ```bash
   gcal-sync user@gmail.com calendar.md --yes
   ```

### Workflow 3: Add New Event

User: "Add a meeting with Alice on Friday at 2 PM"

Steps:
1. Fetch calendar to get current state
2. Edit markdown to add new event (without event-id comment)
3. Preview and apply with gcal-sync

## Markdown Format

### Frontmatter
```yaml
---
calendar_id: user@gmail.com
fetched_at: 2026-03-03T10:00:00-08:00
date_range_start: 2026-03-03
date_range_end: 2026-03-10
timezone: America/Los_Angeles
---
```

### Event Format
```markdown
## 2026-03-03 (Monday)

### Team Standup
<!-- event-id: abc123xyz -->
- **Time:** 9:00 AM - 9:30 AM
- **Location:** Zoom
- **Attendees:** alice@example.com, bob@example.com
- **Description:**
  Daily team sync
  Discuss priorities
```

### Event ID Tracking

- `<!-- event-id: xxx -->` tracks which markdown event maps to which calendar event
- **With ID:** Event will be updated if modified
- **Without ID:** Event will be created as new
- **Removed event:** Event will be deleted from calendar

## Authentication

The tool uses gcloud authentication. User must set up once:

```bash
# Authenticate with calendar scopes
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/calendar

# Set quota project
gcloud auth application-default set-quota-project YOUR_PROJECT_ID

# Enable Calendar API
gcloud services enable calendar-json.googleapis.com --project=YOUR_PROJECT_ID
```

## Safety Rules

**ALWAYS follow these rules:**

1. **Never run gcal-sync without preview first**
   - ALWAYS use `--dry-run` before real sync
   - Show user the preview output
   - Get confirmation before proceeding

2. **Confirm before destructive operations**
   - If changes include DELETES, explicitly warn user
   - If changes include many UPDATES, summarize what will change

3. **Don't retry on cancellation**
   - If user cancels sync, don't automatically retry
   - Ask if they want to make different changes

4. **Verify calendar ID**
   - Make sure you're using the correct calendar email
   - If user mentions multiple calendars, confirm which one

## Error Handling

### Authentication Errors

If authentication fails:
```
✗ Authentication Error: Could not obtain gcloud access token
```

Solution: Guide user through authentication setup (see Authentication section)

### Calendar Not Found

```
✗ Error: Calendar 'invalid@example.com' not found
```

Solution: Verify calendar ID is correct

### No Changes Detected

```
No changes detected. Calendar is already in sync.
```

This is normal - markdown matches calendar state.

### Parse Errors

If markdown format is invalid, tool will show specific error. Fix the markdown format and retry.

## Installation

```bash
cd /Users/ss/development/gcal-skill
pip install -e .
```

Verify:
```bash
gcal-fetch --help
gcal-sync --help
```

## Examples

**Example 1: Quick calendar check**
```bash
gcal-fetch myemail@gmail.com --output today.md --days 1
cat today.md
```

**Example 2: Week optimization**
```bash
# Fetch
gcal-fetch myemail@gmail.com --output week.md --days 7

# (Edit week.md to add breaks, reschedule)

# Preview
gcal-sync myemail@gmail.com week.md --dry-run

# Apply
gcal-sync myemail@gmail.com week.md --yes
```

**Example 3: Add event**
```bash
# Fetch current state
gcal-fetch myemail@gmail.com --output calendar.md --days 7

# Add new event to markdown (no event-id comment):
### New Meeting
- **Time:** 2:00 PM - 3:00 PM
- **Location:** Conference Room

# Sync
gcal-sync myemail@gmail.com calendar.md --yes
```

## Tips for Claude

- When user mentions dates, fetch the appropriate date range
- When editing calendar, explain your reasoning before applying changes
- If sync shows unexpected changes, warn user and ask for confirmation
- For recurring tasks (e.g., "add this meeting every week"), you'll need to add it multiple times or guide user to use Google Calendar's recurring event feature
- Markdown is human-readable - you can summarize events naturally without showing raw markdown

---

**Tool Location:** `/Users/ss/development/gcal-skill/`

**Commands:**
- `gcal-fetch` - Read from calendar
- `gcal-sync` - Write to calendar
