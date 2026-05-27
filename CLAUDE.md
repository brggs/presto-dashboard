# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A custom dashboard for the [Pimoroni Presto](https://shop.pimoroni.com/products/presto) — a MicroPython-based touchscreen device. The device displays a clock, weather, calendar meetings, and Claude Code usage stats. A Mac laptop runs a bridge process that feeds data to the Presto over USB serial.

## Two separate runtimes

The codebase is split into two distinct environments that must never share code:

| Directory | Runtime | Language level |
|-----------|---------|---------------|
| `presto/` | MicroPython on device | No f-strings, no walrus operator, no stdlib modules not available in MicroPython |
| `laptop/` | CPython 3.11+ on macOS | Full Python, pyserial, python-dotenv |

**MicroPython constraint:** All code in `presto/` must use `.format()` instead of f-strings. Check with `python3 -m py_compile presto/widgets/<file>.py` before deploying.

## Architecture

### Data flow

```
Anthropic API ──┐
macOS Calendar ─┼─► laptop_bridge.py ──(USB serial JSON)──► presto/main.py ──► Dashboard.handle_message()
                └──────────────────────────────────────────────────────────────► widgets
```

The bridge sends newline-delimited JSON messages:
- `{"type": "meetings", "data": [...]}` — sent only when meetings change
- `{"type": "claude_stats", "data": {"session_pct": N, "weekly_pct": N}}` — sent every poll

### Presto display layout (480×480px)

```
y=0    ┌─ Header: clock (88px) ───────────────────────────┐
y=88   ├─ separator ─────────────────────────────────────┤
y=92   ├─ Weather (left 240px) │ Meetings (right 240px) ─┤  256px
y=348  ├─ separator ─────────────────────────────────────┤
y=352  ├─ Stats: Claude usage (128px) ───────────────────┤
y=480  └────────────────────────────────────────────────-─┘
```

### Widget pattern

Each widget in `presto/widgets/` follows the same pattern:
- `__init__(display, x, y, w, h, colors)` — stores geometry and color palette
- `draw()` — renders to the display buffer (called every frame at ~5fps)
- `update_*(data)` — called by `Dashboard.handle_message()` when new data arrives

The color palette (`C`) is created once in `Dashboard.__init__` and passed to every widget. Keys: `bg`, `panel`, `accent`, `accent2`, `white`, `gray`, `dim`, `warn`, `alert`, `green`, `red`.

## Running the laptop bridge

```fish
cd laptop
source .venv/bin/activate.fish   # or .venv/bin/activate for bash
python laptop_bridge.py
```

Requires `brew install ical-buddy` for calendar access. The `.env` file (copy from `.env.example`) configures serial port, baud rate, and poll interval.

## Deploying to the Presto

Copy the entire `presto/` directory to the device using Thonny or `mpremote`. Required files:
- `main.py`, `dashboard.py`, `config.py`, `secrets.py` (from `secrets.py.example`)
- All of `widgets/`

`secrets.py` holds WiFi credentials and is gitignored — never commit it.

## Adding a new data source (laptop side)

1. Create `laptop/sources/<name>.py` with a `get_<name>()` function that returns a dict or `None` on failure
2. Import and call it in `laptop_bridge.py`'s main loop
3. Send via `json.dumps({"type": "<msg_type>", "data": result}) + "\n"` over serial

## Adding a new widget (Presto side)

1. Create `presto/widgets/<name>.py` following the widget pattern above
2. Import and instantiate in `Dashboard.__init__`
3. Add a dispatch branch in `Dashboard.handle_message()` for the new message type
4. Call `widget.draw()` from `Dashboard.draw()`

## Verification commands

```bash
# Syntax-check MicroPython-targeted widget code
python3 -m py_compile presto/widgets/stats.py

# Confirm no stale references after a rename
grep -r "youtube" presto/

# Test the Claude usage source in isolation (from laptop/)
python3 -c "from sources.claude_usage import get_claude_usage; print(get_claude_usage())"
```

## `original stuff/`

Pimoroni demo scripts — reference only, not part of the dashboard.
