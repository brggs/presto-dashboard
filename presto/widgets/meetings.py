import time


def _mins_until(start_hhmm, tz_offset=0):
    """Return minutes from now until HH:MM today. Negative if in the past."""
    now = time.localtime()
    now_mins = ((now[3] + tz_offset) % 24) * 60 + now[4]
    h, m = start_hhmm.split(":")
    return int(h) * 60 + int(m) - now_mins


class MeetingsWidget:
    def __init__(self, display, x, y, w, h, colors):
        self.d = display
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.C = colors
        self.meetings = []
        self.tz_offset = 0

    def update(self, meetings):
        self.meetings = meetings

    def draw(self):
        d = self.d
        C = self.C
        x, y, w = self.x, self.y, self.w

        d.set_font("bitmap8")

        # Section header
        d.set_pen(C["accent"])
        d.text("MEETINGS", x + 8, y + 8, scale=3)

        d.set_pen(C["dim"])
        d.rectangle(x + 8, y + 38, w - 16, 1)

        self._draw_meetings(x, y, w)

    def _draw_meetings(self, x, y, w):
        d = self.d
        C = self.C
        row_h = 70

        visible = []
        for meeting in self.meetings:
            end = meeting.get("end")
            if end and ":" in end and _mins_until(end, self.tz_offset) <= 0:
                continue  # meeting has ended
            visible.append(meeting)

        if not visible:
            d.set_pen(C["gray"])
            d.text("No meetings", x + 8, y + 52, scale=3)
            return

        for i, meeting in enumerate(visible[:3]):
            my = y + 44 + i * row_h

            title    = meeting.get("title", "Untitled")
            start    = meeting.get("start", "--:--")
            mins_due = _mins_until(start, self.tz_offset) if ":" in start else None

            # Hairline between rows
            if i > 0:
                d.set_pen(C["dim"])
                d.rectangle(x + 8, my - 4, w - 16, 1)

            # Start time — colour by urgency
            if mins_due is not None and mins_due <= 5:
                time_pen = C["alert"]
            elif mins_due is not None and mins_due <= 15:
                time_pen = C["warn"]
            else:
                time_pen = C["accent"]

            d.set_font("bitmap8")
            d.set_pen(time_pen)
            d.text(start, x + 8, my, scale=3)

            # Countdown badge — right-aligned, same row as start time
            if mins_due is not None:
                if mins_due <= 0:
                    badge     = "NOW"
                    badge_pen = C["alert"]
                elif mins_due < 60:
                    badge     = "{}m".format(mins_due)
                    badge_pen = C["warn"] if mins_due <= 15 else C["gray"]
                else:
                    badge     = "{}h".format(mins_due // 60)
                    badge_pen = C["gray"]

                bw = d.measure_text(badge, scale=3)
                d.set_pen(badge_pen)
                d.text(badge, x + w - bw - 8, my, scale=3)

            # Title — truncated to fit column at scale=2
            max_chars = 16
            title_str = title if len(title) <= max_chars else title[:max_chars - 2] + ".."
            d.set_pen(C["white"])
            d.text(title_str, x + 8, my + 30, scale=2)
