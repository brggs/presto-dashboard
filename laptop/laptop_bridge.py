"""laptop_bridge.py — fetch calendar events and push to Presto over USB serial."""

import glob
import json
import os
import sys
import time

import serial
from dotenv import load_dotenv

from sources.calendar import get_todays_meetings
from sources.claude_usage import get_claude_usage

load_dotenv()

BAUD_RATE   = int(os.getenv("BAUD_RATE", "115200"))
POLL_SECS   = int(os.getenv("POLL_SECS", "60"))
SERIAL_PORT = os.getenv("SERIAL_PORT", "")  # leave blank to auto-detect


def find_presto_port():
    """Return the first /dev/tty.usbmodem* device found, or None."""
    candidates = glob.glob("/dev/tty.usbmodem*")
    return candidates[0] if candidates else None


def send_claude_stats(ser, stats):
    payload = json.dumps({"type": "claude_stats", "data": stats}) + "\n"
    ser.write(payload.encode())
    ser.flush()
    print("  Sent Claude stats: session={session_pct}% weekly={weekly_pct}%".format(**stats))


def send_meetings(ser, meetings):
    payload = json.dumps({"type": "meetings", "data": meetings}) + "\n"
    ser.write(payload.encode())
    ser.flush()
    print("  Sent {n} meeting(s): {titles}".format(
        n=len(meetings),
        titles=[m["start"] + " " + m["title"] for m in meetings],
    ))


def run():
    port = SERIAL_PORT or find_presto_port()
    if not port:
        print("ERROR: No Presto found on a /dev/tty.usbmodem* port.")
        print("       Plug in the Presto via USB and try again.")
        sys.exit(1)

    print(f"Connecting to Presto on {port} at {BAUD_RATE} baud…")
    try:
        ser = serial.Serial(port, BAUD_RATE, timeout=2)
    except serial.SerialException as e:
        print(f"ERROR: Could not open {port}: {e}")
        sys.exit(1)

    print(f"Connected. Polling every {POLL_SECS}s. Ctrl-C to quit.\n")
    last_sent = None

    try:
        while True:
            try:
                meetings = get_todays_meetings()
            except Exception as e:
                print(f"  Calendar error: {e}")
                meetings = []

            if meetings != last_sent:
                try:
                    send_meetings(ser, meetings)
                    last_sent = meetings
                except serial.SerialException as e:
                    print(f"  Serial error: {e} — attempting reconnect…")
                    ser.close()
                    time.sleep(3)
                    port = SERIAL_PORT or find_presto_port()
                    if port:
                        ser = serial.Serial(port, BAUD_RATE, timeout=2)
                        print(f"  Reconnected on {port}")
                    else:
                        print("  Presto not found, waiting…")
            else:
                print("  No change, skipping send.")

            claude_stats = get_claude_usage()
            if claude_stats:
                send_claude_stats(ser, claude_stats)
            else:
                print("  Claude usage unavailable.")

            time.sleep(POLL_SECS)

    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        ser.close()


if __name__ == "__main__":
    run()
