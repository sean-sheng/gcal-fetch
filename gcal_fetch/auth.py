"""Authentication using gcloud credentials."""
import json
import subprocess
from pathlib import Path
from typing import Optional, Tuple


class AuthenticationError(Exception):
    """Raised when authentication fails."""
    pass


def get_quota_project() -> Optional[str]:
    """
    Get quota project from application default credentials.

    Returns:
        Quota project ID if found, None otherwise
    """
    creds_path = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"

    if not creds_path.exists():
        return None

    try:
        with open(creds_path) as f:
            creds_data = json.load(f)
            return creds_data.get("quota_project_id")
    except (json.JSONDecodeError, IOError):
        return None


def get_access_token() -> str:
    """
    Get Google OAuth access token from gcloud.

    Tries in order:
    1. gcloud auth application-default print-access-token
    2. gcloud auth print-access-token (fallback)

    Returns:
        OAuth access token string

    Raises:
        AuthenticationError: If no valid token can be obtained
    """
    token_sources = [
        (['gcloud', 'auth', 'application-default', 'print-access-token'], 'application-default'),
        (['gcloud', 'auth', 'print-access-token'], 'user account'),
    ]

    for cmd, label in token_sources:
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()

        except FileNotFoundError:
            raise AuthenticationError(
                "gcloud CLI not found. Install from https://cloud.google.com/sdk"
            )
        except subprocess.TimeoutExpired:
            continue

    raise AuthenticationError(
        "Could not obtain gcloud access token.\n\n"
        "To fix this:\n"
        "1. Authenticate with Calendar scopes:\n"
        "   gcloud auth application-default login \\\n"
        "     --scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/calendar\n\n"
        "2. Set a quota project (requires a GCP project with Calendar API enabled):\n"
        "   gcloud auth application-default set-quota-project YOUR_PROJECT_ID\n\n"
        "3. Enable Calendar API on your project:\n"
        "   gcloud services enable calendar-json.googleapis.com --project=YOUR_PROJECT_ID\n\n"
        "See README.md for detailed setup instructions."
    )
