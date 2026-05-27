import machine

DAYS   = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class ClockWidget:
    def __init__(self, display, x, y, w, h, colors, tz_offset=0):
        self.d = display
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.C = colors
        self.tz_offset = tz_offset

    def draw(self):
        d = self.d
        C = self.C
        x, y, w = self.x, self.y, self.w

        dt = machine.RTC().datetime()
        # dt = (year, month, day, weekday, hour, minute, second, subsecond)
        hour   = (dt[4] + self.tz_offset) % 24
        minute = dt[5]

        d.set_font("bitmap8")

        # --- "DASH" app title (left side) ---
        d.set_pen(C["accent"])
        d.text("DASH", x + 10, y + 12, scale=4)

        # --- Date below title ---
        date_str = "{} {:02d} {} {}".format(
            DAYS[dt[3]], dt[2], MONTHS[dt[1] - 1], dt[0]
        )
        d.set_pen(C["gray"])
        d.text(date_str, x + 10, y + 54, scale=3)

        # --- Clock: HH:MM (right side, large) ---
        time_str = "{:02d}:{:02d}".format(hour, minute)
        d.set_pen(C["white"])
        tw = d.measure_text(time_str, scale=5)
        d.text(time_str, w - tw - 20, y + 8, scale=5)
