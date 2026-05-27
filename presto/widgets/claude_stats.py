def _pct_str(n):
    return "{:.0f}%".format(n)


def _usage_color(pct, C):
    return C["alert"] if pct >= 85 else C["warn"] if pct >= 60 else C["green"]


class ClaudeStatsWidget:
    def __init__(self, display, x, y, w, h, colors):
        self.d = display
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.C = colors
        self.data = {}

    def update_claude(self, data):
        self.data = data

    def draw(self):
        d = self.d
        C = self.C
        x, y = self.x, self.y
        mid = x + self.w // 2

        d.set_font("bitmap8")

        # Section header
        d.set_pen(C["warn"])
        d.text("CLAUDE USAGE", x + 8, y + 6, scale=3)

        d.set_pen(C["dim"])
        d.rectangle(x + 8, y + 38, self.w - 16, 1)

        # Left column — SESSION
        d.set_pen(C["gray"])
        d.text("SESSION", x + 16, y + 46, scale=2)

        session_pct = self.data.get("session_pct")
        if session_pct is not None:
            d.set_pen(_usage_color(session_pct, C))
            val = _pct_str(session_pct)
        else:
            d.set_pen(C["gray"])
            val = "--"
        d.text(val, x + 16, y + 68, scale=4)

        session_reset = self.data.get("session_reset")
        if session_reset:
            d.set_pen(C["gray"])
            d.text("resets " + session_reset, x + 16, y + 104, scale=2)

        # Right column — 7 DAY
        d.set_pen(C["gray"])
        d.text("7 DAY", mid + 16, y + 46, scale=2)

        weekly_pct = self.data.get("weekly_pct")
        if weekly_pct is not None:
            d.set_pen(_usage_color(weekly_pct, C))
            val = _pct_str(weekly_pct)
        else:
            d.set_pen(C["gray"])
            val = "--"
        d.text(val, mid + 16, y + 68, scale=4)

        weekly_reset = self.data.get("weekly_reset")
        if weekly_reset:
            d.set_pen(C["gray"])
            d.text("resets " + weekly_reset, mid + 16, y + 104, scale=2)
