# Presto Dash

A custom dashboard for the [Pimoroni Presto](https://shop.pimoroni.com/products/presto) — a 480×480 touchscreen MicroPython device that sits on your desk and shows:

- a big clock
- local weather (current conditions + today's high/low)
- your next few calendar meetings
- your Claude Code usage (current 5-hour session %, rolling 7-day %)

<!-- TODO: drop a photo of the device in here -->

A Mac laptop runs a small bridge process that polls your calendar and the Anthropic OAuth usage API, then streams the results to the Presto over USB serial. The Presto itself only needs WiFi for weather and NTP.

## How it fits together

```
   ── LAPTOP (macOS) ─────────────────────┐   ┌── PRESTO (device) ──────────┐
                                          │   │                             │
   ┌──────────────────┐                   │   │     ┌────────────────┐      │
   │  Anthropic API   │──┐                │   │     │   Open-Meteo   │      │
   └──────────────────┘  │                │   │     └───────┬────────┘      │
                         ▼                │   │             │ WiFi          │
   ┌──────────────────┐  ┌──────────────┐ │   │             ▼               │
   │  macOS Calendar  │─►│ laptop_bridge│─┼───┼──► Dashboard.handle_message()
   └──────────────────┘  └──────────────┘ │   │             │               │
                          USB serial JSON │   │             ▼               │
                                          │   │         widgets/            │
   ───────────────────────────────────────┘   └─────────────────────────────┘
```

The bridge sends newline-delimited JSON over the USB serial link:

- `{"type": "meetings",     "data": [...]}` — only when meetings change
- `{"type": "claude_stats", "data": {...}}` — every poll (default 60s)

The weather widget fetches directly from [Open-Meteo](https://open-meteo.com/) over WiFi — no API key required.

## Repo layout

| Path | What it is | Runtime |
|---|---|---|
| [`presto/`](presto/) | Code that runs on the device | MicroPython |
| [`laptop/`](laptop/) | Bridge process that feeds the device | CPython 3.11+ on macOS |
| [`docs/`](docs/) | Implementation notes / design history | — |
| `original stuff/` | Pimoroni demo scripts, kept for reference | not in repo |

The two runtimes deliberately share no code. MicroPython on the Presto doesn't have f-strings, walrus, or most of the stdlib — everything in `presto/` is written to that constraint.

## Quick start

You'll need:

- A Pimoroni Presto, flashed with the [latest Pimoroni MicroPython firmware](https://github.com/pimoroni/presto/releases)
- A Mac (the bridge is macOS-only — see "PC version" below)
- A USB-C cable that does data (not power-only)
- `brew install ical-buddy` for calendar access

### 1. Set up the laptop bridge

See [`laptop/README.md`](laptop/README.md) for full instructions. In short:

```fish
cd laptop
python3 -m venv .venv
source .venv/bin/activate.fish
pip install -r requirements.txt
cp .env.example .env
```

### 2. Deploy the Presto code

Copy everything in [`presto/`](presto/) onto the device using [Thonny](https://thonny.org/) or [`mpremote`](https://docs.micropython.org/en/latest/reference/mpremote.html):

```bash
mpremote cp -r presto/ :
```

Before deploying, create `presto/secrets.py` from the example and fill in your WiFi:

```bash
cp presto/secrets.py.example presto/secrets.py
# then edit presto/secrets.py
```

Edit [`presto/config.py`](presto/config.py) to set your weather location:

```python
PLACE_NAME = "London"
COUNTRY = "GB"
TEMPERATURE_UNIT = "celsius"   # or "fahrenheit"
```

### 3. Run

Plug the Presto into the Mac via USB, then:

```fish
cd laptop
source .venv/bin/activate.fish
python laptop_bridge.py
```

The device will boot, connect to WiFi, fetch weather, and start receiving meetings + Claude stats over serial.

## Calendar sync

The bridge reads from **macOS Calendar.app** via [icalBuddy](https://hasseg.org/icalBuddy/). It doesn't talk to Google Calendar or Exchange directly — instead, use the standard macOS tools to subscribe to those calendars in Calendar.app, and they'll show up automatically.

Set `CALENDAR_ACCOUNT` in `laptop/.env` to filter to one account if you have several.

## PC / Linux version

The bridge is macOS-only because it shells out to `icalBuddy` and reads the Claude Code OAuth token from the macOS Keychain. The Presto-side code is platform-agnostic — only the bridge needs porting.

If you'd like to contribute a Windows or Linux equivalent, please do open a PR. The two things that need replacing are:

- `laptop/sources/calendar.py` — get today's meetings from your platform's calendar
- `laptop/sources/claude_usage.py` — read the Claude Code OAuth token from wherever it lives on your platform

The wire format (newline-delimited JSON over serial) and the Presto side stay the same.

## Adding things

- **A new data source** (laptop side): create `laptop/sources/<name>.py` exposing a `get_<name>()` function that returns a dict, then wire it into `laptop_bridge.py`'s main loop and send via `json.dumps({"type": "<msg>", "data": result})`.
- **A new widget** (Presto side): create `presto/widgets/<name>.py` following the `__init__ / draw / update_*` pattern, instantiate it in `Dashboard.__init__`, dispatch its message type in `Dashboard.handle_message()`, and call its `draw()` from `Dashboard.draw()`.

[`CLAUDE.md`](CLAUDE.md) has more detail on the conventions.

## Credits

- [Pimoroni](https://shop.pimoroni.com/) for the Presto hardware and MicroPython libraries
- [Open-Meteo](https://open-meteo.com/) for the no-key weather API
- [icalBuddy](https://hasseg.org/icalBuddy/) for fast macOS calendar queries
- The Claude usage widget is based on the reverse-engineering work in [this blog post](https://codelynx.dev/posts/claude-code-usage-limits-statusline) — the same OAuth flow Claude Code itself uses

## License

[MIT](LICENSE)
