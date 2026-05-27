from widgets.clock    import ClockWidget
from widgets.weather  import WeatherWidget
from widgets.meetings import MeetingsWidget, _mins_until
from widgets.claude_stats import ClaudeStatsWidget
import config


class Dashboard:
    # Layout constants (pixels, 480x480 full-res display)
    #
    #  y=0   ┌─ Header: DASH title + clock ─────────────────┐
    #        │  (88px)                                       │
    #  y=88  ├─ separator ──────────────────────────────────┤
    #  y=92  ├─ Body: Weather (left) │ Meetings (right) ────┤
    #        │  (256px)                                      │
    # y=348  ├─ separator ──────────────────────────────────┤
    # y=352  ├─ Stats: Claude usage ────────────────────────────┤
    #        │  (128px)                                      │
    # y=480  └──────────────────────────────────────────────┘

    HEADER_H = 88
    BODY_Y   = 92
    BODY_H   = 256
    STATS_Y  = 352    # BODY_Y + BODY_H + 4

    def __init__(self, presto, display, width, height, wifi_ok=False):
        self.presto   = presto
        self.display  = display
        self.W        = width
        self.H        = height
        self.wifi_ok  = wifi_ok

        d = display
        self.C = {
            "bg":      d.create_pen(15,  15,  25),
            "panel":   d.create_pen(22,  28,  42),
            "accent":  d.create_pen(0,   220, 200),   # teal
            "accent2": d.create_pen(80,  160, 255),   # blue
            "white":   d.create_pen(240, 240, 240),
            "gray":    d.create_pen(120, 120, 150),
            "dim":     d.create_pen(40,  45,  65),
            "warn":    d.create_pen(255, 160, 0),
            "alert":   d.create_pen(255, 60,  60),
            "green":   d.create_pen(80,  200, 120),
            "red":     d.create_pen(230, 50,  50),
        }

        half_w  = width // 2
        stats_h = height - self.STATS_Y

        self.clock_w    = ClockWidget(d, 0, 0, width, self.HEADER_H, self.C)
        self.weather_w  = WeatherWidget(d, 0, self.BODY_Y,
                                        half_w - 1, self.BODY_H, self.C,
                                        place=config.PLACE_NAME,
                                        country=config.COUNTRY,
                                        unit=config.TEMPERATURE_UNIT)
        self.meetings_w = MeetingsWidget(d, half_w + 1, self.BODY_Y,
                                         width - half_w - 1, self.BODY_H, self.C)
        self.stats_w    = ClaudeStatsWidget(d, 0, self.STATS_Y, width, stats_h, self.C)

    # ------------------------------------------------------------------
    # Message dispatch — called by main loop when serial data arrives
    # ------------------------------------------------------------------
    def refresh_weather(self):
        self.weather_w.fetch()
        if self.weather_w.tz_offset is not None:
            self.clock_w.tz_offset    = self.weather_w.tz_offset
            self.meetings_w.tz_offset = self.weather_w.tz_offset

    def handle_message(self, msg):
        t = msg.get("type")
        if t == "meetings":
            self.meetings_w.update(msg.get("data", []))
        elif t == "claude_stats":
            self.stats_w.update_claude(msg.get("data", {}))

    # ------------------------------------------------------------------
    # Draw — called every frame
    # ------------------------------------------------------------------
    def draw(self):
        d = self.display
        C = self.C

        d.set_pen(C["bg"])
        d.clear()

        # Header
        self.clock_w.draw()
        self._wifi_dot()
        self._separator(self.HEADER_H)

        # Body: weather (left) | meetings (right)
        d.set_pen(C["dim"])
        d.rectangle(self.W // 2 - 1, self.BODY_Y, 2, self.BODY_H)
        self.weather_w.draw()
        self.meetings_w.draw()

        # Stats bar
        self._separator(self.STATS_Y - 2)
        self.stats_w.draw()

        self._update_backlight()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _separator(self, y):
        self.display.set_pen(self.C["dim"])
        self.display.rectangle(0, y, self.W, 2)

    def _wifi_dot(self):
        """Small status dot — green=connected, red=no WiFi."""
        d = self.display
        colour = self.C["green"] if self.wifi_ok else self.C["red"]
        d.set_pen(colour)
        d.circle(self.W - 10, 10, 6)

    def _update_backlight(self):
        tz = self.meetings_w.tz_offset
        min_mins = None
        for meeting in self.meetings_w.meetings:
            start = meeting.get("start", "")
            if ":" not in start:
                continue
            mins = _mins_until(start, tz)
            if mins > 0 and (min_mins is None or mins < min_mins):
                min_mins = mins

        if min_mins is not None and min_mins <= 1:
            r, g, b = 255, 0, 0      # red — 1 minute to go
        elif min_mins is not None and min_mins <= 5:
            r, g, b = 255, 215, 0    # yellow — up to 5 minutes to go
        else:
            r, g, b = 0, 0, 0        # off

        for i in range(7):
            self.presto.set_led_rgb(i, r, g, b)
