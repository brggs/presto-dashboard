# Presto Laptop Bridge

Fetches today's meetings from macOS Calendar.app and Claude Code usage stats, then pushes them to the Presto over USB serial.

## Prerequisites

- Python 3.11+
- [icalBuddy](https://hasseg.org/icalBuddy/) — for fast calendar queries:
  ```
  brew install ical-buddy
  ```

## Setup

```fish
cd laptop
python3 -m venv .venv
source .venv/bin/activate.fish
pip install -r requirements.txt
cp .env.example .env
```

The first time icalBuddy runs, macOS will prompt for Calendar access — allow it.

## Configuration

Edit `.env` if needed:

| Variable | Default | Description |
|---|---|---|
| `SERIAL_PORT` | *(auto-detect)* | e.g. `/dev/tty.usbmodem101`. Leave blank to auto-detect. |
| `BAUD_RATE` | `115200` | Must match the Presto. |
| `POLL_SECS` | `60` | How often to re-fetch and send data. |
| `CALENDAR_ACCOUNT` | *(all calendars)* | iCloud or Exchange email to filter events. Leave blank to show all. |

## Running

```fish
source .venv/bin/activate.fish
python laptop_bridge.py
```

Plug the Presto in via USB before starting. The script will auto-detect it on `/dev/tty.usbmodem*`, then every 60 seconds push updated meetings (only when changed) and Claude usage stats.

Press `Ctrl-C` to stop.

## What it sends

Newline-delimited JSON over the serial link:

- `{"type": "meetings",     "data": [{"title": "...", "start": "HH:MM", "end": "HH:MM"}, ...]}` — only when the list changes
- `{"type": "claude_stats", "data": {"session_pct": N, "weekly_pct": N, "session_reset": "...", "weekly_reset": "..."}}` — every poll

## Data sources

- **Calendar** — `sources/calendar.py` shells out to `icalBuddy` for today's events from Calendar.app. To pull in Google or Exchange events, subscribe to those calendars in Calendar.app first.
- **Claude usage** — `sources/claude_usage.py` reads the Claude Code OAuth token from the macOS Keychain (`security find-generic-password -s "Claude Code-credentials"`) and calls `https://api.anthropic.com/api/oauth/usage`. The token is refreshed automatically by Claude Code itself, so no manual maintenance is needed.

## Troubleshooting

**"No Presto found on a /dev/tty.usbmodem* port"**
The cable might be power-only — try a different USB-C cable. Or set `SERIAL_PORT` explicitly in `.env` after checking `ls /dev/tty.usbmodem*`.

**"icalBuddy error" or no meetings showing**
macOS needs to grant Calendar access to your terminal (or to whatever is running the bridge). Go to *System Settings → Privacy & Security → Calendars* and tick the relevant app. Re-run after granting.

**"Claude usage unavailable"**
You need to be logged in to Claude Code on this Mac at least once so the OAuth token is in the Keychain. Run `claude` once and complete the login flow.

**Serial drops out / reconnects repeatedly**
The bridge will try to reconnect automatically, but if it happens often check the cable, and avoid USB hubs if possible.
