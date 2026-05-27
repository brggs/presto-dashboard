"""
Presto Dash — main entry point.

Boot sequence:
  1. 3-second delay (Ctrl+C here in Thonny to drop to REPL)
  2. WiFi connect (reads secrets.py)
  3. NTP time sync
  4. Main loop: read USB serial, redraw dashboard
"""

import time
import sys
import json
import select
import ntptime
from presto import Presto

import config
from dashboard import Dashboard


# ---------------------------------------------------------------------------
# Boot delay — interrupt here for REPL access during development
# ---------------------------------------------------------------------------
print("Presto Dash booting... (Ctrl+C within 3s for REPL)")
time.sleep(3)

# ---------------------------------------------------------------------------
# Display init
# ---------------------------------------------------------------------------
presto  = Presto(full_res=True, ambient_light=False)
display = presto.display
WIDTH, HEIGHT = display.get_bounds()

# Temporary pens for the splash screen
BG    = display.create_pen(15,  15,  25)
TEAL  = display.create_pen(0,   220, 200)
GRAY  = display.create_pen(120, 120, 150)

def splash(msg):
    display.set_pen(BG)
    display.clear()
    display.set_font("bitmap8")
    display.set_pen(TEAL)
    display.text("PRESTO DASH", 10, HEIGHT // 2 - 24, scale=3)
    display.set_pen(GRAY)
    display.text(msg, 10, HEIGHT // 2 + 28, scale=2)
    presto.update()

# ---------------------------------------------------------------------------
# WiFi
# ---------------------------------------------------------------------------
splash("Connecting to WiFi...")
wifi_ok = False
try:
    wifi_ok = presto.connect()
    print("WiFi:", "OK" if wifi_ok else "FAILED")
except Exception as e:
    print("WiFi error:", e)

# ---------------------------------------------------------------------------
# NTP
# ---------------------------------------------------------------------------
if wifi_ok:
    splash("Syncing time...")
    try:
        ntptime.settime()
        print("NTP: synced")
    except Exception as e:
        print("NTP error:", e)

# ---------------------------------------------------------------------------
# Serial input setup (non-blocking poll on USB CDC / sys.stdin)
# ---------------------------------------------------------------------------
_poll = select.poll()
_poll.register(sys.stdin, select.POLLIN)
serial_buf = ""

# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
dash = Dashboard(presto, display, WIDTH, HEIGHT, wifi_ok=wifi_ok)

# Initial weather fetch
if wifi_ok:
    splash("Fetching weather...")
    dash.refresh_weather()

last_ntp     = time.time()
last_weather = time.time()
NTP_INTERVAL     = 3600                      # re-sync every hour
WEATHER_INTERVAL = config.WEATHER_REFRESH_SECS

print("Dashboard running.")

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
while True:

    # --- Non-blocking USB serial read ---
    if _poll.poll(0):
        try:
            ch = sys.stdin.read(1)
        except Exception:
            ch = ""

        if ch in ("\n", "\r"):
            line = serial_buf.strip()
            serial_buf = ""
            if line:
                try:
                    msg = json.loads(line)
                    dash.handle_message(msg)
                except ValueError as e:
                    print("JSON parse error:", e)
        else:
            serial_buf += ch
            # Guard against runaway buffer (e.g. corrupted stream)
            if len(serial_buf) > 4096:
                print("Serial buffer overflow — resetting")
                serial_buf = ""

    # --- Periodic refreshes ---
    now = time.time()
    if wifi_ok and now - last_weather > WEATHER_INTERVAL:
        dash.refresh_weather()
        last_weather = now

    if wifi_ok and now - last_ntp > NTP_INTERVAL:
        try:
            ntptime.settime()
            last_ntp = now
        except Exception:
            pass

    # --- Draw & update display ---
    dash.draw()
    presto.update()

    time.sleep_ms(200)  # ~5 fps — plenty for a dashboard
