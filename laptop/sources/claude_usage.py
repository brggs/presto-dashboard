import json
import subprocess
import urllib.request
from datetime import datetime


def _format_reset(iso_str):
    if not iso_str:
        return None
    try:
        # API returns ISO 8601, e.g. "2026-05-27T18:00:00Z"
        s = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s).astimezone()
        now = datetime.now().astimezone()
        if dt.date() == now.date():
            return dt.strftime("%H:%M")
        delta_days = (dt.date() - now.date()).days
        if delta_days == 1:
            return "tmrw " + dt.strftime("%H:%M")
        if 0 < delta_days < 7:
            return dt.strftime("%a %H:%M")
        return dt.strftime("%b %d")
    except Exception:
        return None


def get_claude_usage():
    try:
        result = subprocess.run(
            ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            return None
        creds = json.loads(result.stdout.strip())
        token = creds["claudeAiOauth"]["accessToken"]
    except Exception:
        return None

    try:
        req = urllib.request.Request(
            "https://api.anthropic.com/api/oauth/usage",
            headers={
                "Authorization": "Bearer " + token,
                "anthropic-beta": "oauth-2025-04-20",
                "User-Agent": "claude-code/2.0.31",
                "Accept": "application/json, text/plain, */*",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None

    try:
        five_hour = data.get("five_hour") or {}
        seven_day = data.get("seven_day") or {}
        fh_util = five_hour.get("utilization")
        sd_util = seven_day.get("utilization")
        session_pct = round(fh_util, 1) if fh_util is not None else None
        weekly_pct = round(sd_util, 1) if sd_util is not None else None
        return {
            "session_pct": session_pct,
            "weekly_pct": weekly_pct,
            "session_reset": _format_reset(five_hour.get("resets_at")),
            "weekly_reset": _format_reset(seven_day.get("resets_at")),
        }
    except Exception:
        return None
