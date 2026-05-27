"""Fetch today's meetings from macOS Calendar.app via icalBuddy."""

import os
import subprocess
from datetime import datetime


def get_todays_meetings(max_count=5):
    """Return a list of today's upcoming meetings sorted by start time.

    Each item is a dict: {"title": str, "start": "HH:MM"}
    Requires: brew install ical-buddy
    """
    account = os.getenv("CALENDAR_ACCOUNT", "")
    cmd = [
        "icalBuddy",
        "--noCalendarNames",
        "--timeFormat", "%H:%M",
        "--bullet", "",
        "eventsToday",
    ]
    if account:
        cmd = cmd[:-1] + ["--includeCals", account, "eventsToday"]
    result = subprocess.run(
        cmd,
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        raise RuntimeError(f"icalBuddy error: {result.stderr.strip()}")

    # Output format (one event per pair of lines):
    #   Event Title
    #       HH:MM - HH:MM
    now_mins = datetime.now().hour * 60 + datetime.now().minute
    meetings = []
    lines = result.stdout.splitlines()
    current_title = None

    for line in lines:
        if not line.strip():
            continue
        if line[0] != " " and line[0] != "\t":
            # Non-indented = event title
            current_title = line.strip()
        elif current_title:
            # Indented = time info for the previous title
            time_part = line.strip()
            parts = time_part.split(" - ")
            start = parts[0].strip()
            end = parts[1].strip() if len(parts) > 1 else None
            if ":" not in start:
                continue
            try:
                h, m = start.split(":")
                start_mins = int(h) * 60 + int(m)
                end_mins = None
                if end and ":" in end:
                    eh, em = end.split(":")
                    end_mins = int(eh) * 60 + int(em)
            except ValueError:
                continue
            # Skip meetings that have ended, but keep for 5 minutes after start
            if end_mins is not None and end_mins <= now_mins and now_mins >= start_mins + 5:
                current_title = None
                continue
            entry = {"title": current_title, "start": start, "_start_mins": start_mins}
            if end:
                entry["end"] = end
            meetings.append(entry)
            current_title = None

    meetings.sort(key=lambda e: e["_start_mins"])
    return [{"title": m["title"], "start": m["start"]} for m in meetings[:max_count]]
