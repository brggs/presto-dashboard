import gc
import math

try:
    import urequests as requests
except ImportError:
    import requests


# ---------------------------------------------------------------------------
# Networking helpers
# ---------------------------------------------------------------------------

def _http_get_json(url):
    r = requests.get(url)
    try:
        if r.status_code != 200:
            raise RuntimeError("HTTP {}".format(r.status_code))
        return r.json()
    finally:
        r.close()
        gc.collect()


def _geocode(place, country):
    url = (
        "https://geocoding-api.open-meteo.com/v1/search"
        "?name={}&count=1&language=en&format=json&country={}"
    ).format(place.replace(" ", "%20"), country)
    data = _http_get_json(url)
    results = data.get("results", [])
    if not results:
        raise RuntimeError("No geocoding result for: {}".format(place))
    top = results[0]
    return float(top["latitude"]), float(top["longitude"]), top.get("name", place)


def _fetch_weather(lat, lon, unit):
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude={}&longitude={}"
        "&current=temperature_2m,weather_code"
        "&daily=precipitation_probability_max"
        "&timezone=auto"
        "&temperature_unit={}"
    ).format(lat, lon, unit)
    data = _http_get_json(url)
    current = data.get("current", {})
    daily   = data.get("daily",   {})
    temp    = current.get("temperature_2m", None)
    code    = current.get("weather_code",   None)
    probs   = daily.get("precipitation_probability_max", [])
    rain    = probs[0] if probs else None
    utc_offset_seconds = data.get("utc_offset_seconds", None)
    return temp, code, rain, utc_offset_seconds


# ---------------------------------------------------------------------------
# Code interpretation
# ---------------------------------------------------------------------------

_CODE_DESC = {
    0:  "Clear",          1:  "Mainly clear",
    2:  "Partly cloudy",  3:  "Overcast",
    45: "Fog",            48: "Rime fog",
    51: "Light drizzle",  53: "Drizzle",      55: "Heavy drizzle",
    61: "Light rain",     63: "Rain",          65: "Heavy rain",
    71: "Light snow",     73: "Snow",          75: "Heavy snow",
    80: "Rain showers",   81: "Rain showers",  82: "Heavy showers",
    95: "Thunderstorm",
}

def _code_to_desc(code):
    return _CODE_DESC.get(code, "Code {}".format(code))

def _code_to_icon(code):
    if code in (0, 1):                              return "sun"
    if code in (2, 3):                              return "cloud"
    if code in (45, 48):                            return "fog"
    if code in (51, 53, 55, 61, 63, 65, 80, 81, 82): return "rain"
    if code in (71, 73, 75):                        return "snow"
    if code in (95,):                               return "storm"
    return "unknown"


# ---------------------------------------------------------------------------
# Icon drawing  (center point x, y; sized for ~100px zone)
# ---------------------------------------------------------------------------

def _draw_sun(d, x, y):
    d.set_pen(d.create_pen(255, 220, 0))
    d.circle(x, y, 30)
    for deg in range(0, 360, 45):
        a = math.radians(deg)
        d.line(x + int(math.cos(a) * 38), y + int(math.sin(a) * 38),
               x + int(math.cos(a) * 52), y + int(math.sin(a) * 52))


def _draw_cloud(d, x, y):
    d.set_pen(d.create_pen(200, 210, 225))
    d.circle(x - 24, y + 6,  22)
    d.circle(x,      y - 10, 30)
    d.circle(x + 24, y + 6,  22)
    d.rectangle(x - 24, y + 6, 48, 26)


def _draw_rain(d, x, y):
    _draw_cloud(d, x, y)
    d.set_pen(d.create_pen(100, 180, 255))
    for i in range(-18, 30, 12):
        d.line(x + i, y + 32, x + i - 10, y + 55)


def _draw_snow(d, x, y):
    _draw_cloud(d, x, y)
    d.set_pen(d.create_pen(255, 255, 255))
    for i in (-18, 0, 18):
        d.circle(x + i, y + 44, 5)


def _draw_storm(d, x, y):
    _draw_cloud(d, x, y)
    d.set_pen(d.create_pen(255, 220, 0))
    d.line(x + 8,  y + 32, x - 8,  y + 55)
    d.line(x - 8,  y + 55, x + 12, y + 55)
    d.line(x + 12, y + 55, x,      y + 75)


def _draw_fog(d, x, y):
    _draw_cloud(d, x, y)
    d.set_pen(d.create_pen(160, 170, 190))
    for oy in range(32, 62, 12):
        d.line(x - 36, y + oy, x + 36, y + oy)


def _draw_icon(d, icon, x, y):
    if   icon == "sun":   _draw_sun(d, x, y)
    elif icon == "cloud": _draw_cloud(d, x, y)
    elif icon == "rain":  _draw_rain(d, x, y)
    elif icon == "snow":  _draw_snow(d, x, y)
    elif icon == "storm": _draw_storm(d, x, y)
    elif icon == "fog":   _draw_fog(d, x, y)


# ---------------------------------------------------------------------------
# Widget
# ---------------------------------------------------------------------------

class WeatherWidget:
    def __init__(self, display, x, y, w, h, colors, place="London",
                 country="GB", unit="celsius"):
        self.d       = display
        self.x       = x
        self.y       = y
        self.w       = w
        self.h       = h
        self.C       = colors
        self.place   = place
        self.country = country
        self.unit    = unit

        self.lat    = None
        self.lon    = None
        self.city   = place
        self.data   = None   # (temp, code, rain_prob) or None
        self.error  = None
        self.tz_offset = None  # hours, derived from utc_offset_seconds after fetch

    def fetch(self):
        """Fetch weather from Open-Meteo. Call after WiFi is connected."""
        try:
            if self.lat is None:
                self.lat, self.lon, self.city = _geocode(self.place, self.country)
            temp, code, rain, utc_offset_seconds = _fetch_weather(self.lat, self.lon, self.unit)
            self.data  = (temp, code, rain)
            self.error = None
            if utc_offset_seconds is not None:
                self.tz_offset = utc_offset_seconds // 3600
        except Exception as e:
            self.error = str(e)
            print("Weather fetch error:", e)

    def draw(self):
        d = self.d
        C = self.C
        x, y, w = self.x, self.y, self.w

        d.set_font("bitmap8")

        # Section header
        d.set_pen(C["accent2"])
        d.text("WEATHER", x + 8, y + 8, scale=3)

        d.set_pen(C["dim"])
        d.rectangle(x + 8, y + 38, w - 16, 1)

        if self.data is None:
            self._draw_placeholder(x, y, w)
        else:
            self._draw_live(x, y, w)

    def _draw_placeholder(self, x, y, w):
        d = self.d
        C = self.C
        d.set_font("bitmap8")
        d.set_pen(C["white"])
        d.text("--", x + 8, y + 48, scale=5)
        d.set_pen(C["gray"])
        d.text("deg C",      x + 8, y + 100, scale=3)
        d.text("Rain  --%",  x + 8, y + 134, scale=3)

    def _draw_live(self, x, y, w):
        d = self.d
        C = self.C
        temp, code, rain = self.data

        # --- Icon (left column, center at x+55, y+85) ---
        icon = _code_to_icon(code)
        _draw_icon(d, icon, x + 55, y + 85)

        # --- Temperature (right of icon) ---
        d.set_font("bitmap8")
        if temp is not None:
            t_str = "{:.0f}".format(temp)
            d.set_pen(C["white"])
            tw = d.measure_text(t_str, scale=4)
            d.text(t_str, x + 118, y + 52, scale=4)
            d.set_pen(C["gray"])
            d.text("C", x + 118 + tw + 4, y + 57, scale=3)
        else:
            d.set_pen(C["gray"])
            d.text("--", x + 118, y + 52, scale=4)

        # --- Description ---
        desc = _code_to_desc(code)
        if len(desc) > 13:
            desc = desc[:11] + ".."
        d.set_pen(C["white"])
        d.text(desc, x + 8, y + 168, scale=2)

        # --- Rain probability ---
        if rain is not None:
            d.set_pen(C["accent2"])
            d.text("Rain  {}%".format(rain), x + 8, y + 194, scale=3)
        else:
            d.set_pen(C["gray"])
            d.text("Rain  --%", x + 8, y + 194, scale=3)
