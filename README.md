# gcal-fetch

Fetch Google Calendar events and convert to Markdown.

## Installation

```bash
pip install -e .
```

## Authentication

**Important:** Calendar API requires both authentication AND a quota project.

### Step 1: Authenticate with Calendar Scopes

```bash
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/calendar
```

### Step 2: Set Quota Project

You need a Google Cloud project with Calendar API enabled:

```bash
# Create a new project (or use existing one)
gcloud projects create my-calendar-project --name="Calendar Tools"

# Set as quota project
gcloud auth application-default set-quota-project my-calendar-project

# Enable Calendar API for the project
gcloud services enable calendar-json.googleapis.com --project=my-calendar-project
```

**Note:** You need `serviceusage.services.use` permission on the project.

## Usage

```bash
# Fetch 7 days of events
gcal-fetch your-email@gmail.com --output calendar.md --days 7

# Fetch 30 days (default)
gcal-fetch your-email@gmail.com --output calendar.md

# Specify timezone
gcal-fetch your-email@gmail.com --output calendar.md --timezone America/New_York
```

## Troubleshooting

### "Access denied to calendar"
- Verify you're authenticated: `gcloud auth list`
- Check quota project is set: `cat ~/.config/gcloud/application_default_credentials.json | grep quota_project_id`
- Ensure Calendar API is enabled on your quota project

### "requires a quota project"
- Run: `gcloud auth application-default set-quota-project YOUR_PROJECT_ID`
- Ensure you have permissions on the project

### "Command not found: gcal-fetch"
- Add to PATH: `export PATH="$HOME/Library/Python/3.14/bin:$PATH"`
- Or use full path: `~/Library/Python/3.14/bin/gcal-fetch`
