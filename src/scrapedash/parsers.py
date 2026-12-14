"""One parser per site layout. Each returns a list of raw dicts."""
from html.parser import HTMLParser
import re


class _Collector(HTMLParser):
    """Collects text per (tag, class/attr) marker as the document streams by."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.events = []  # (marker, text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        marker = (tag, a.get("class", ""), a.get("data-k", ""))
        self.stack.append(marker)
        if tag in ("tr", "article", "dl"):
            self.events.append(("OPEN", tag))

    def handle_endtag(self, tag):
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        t = data.strip()
        if t and self.stack:
            self.events.append((self.stack[-1], t))


def _events(html):
    c = _Collector()
    c.feed(html)
    return c.events


def parse_tradeboard(html):
    out, cur = [], None
    for ev, t in _events(html):
        if ev == "OPEN":
            cur = None if t != "tr" else {}
            if cur is not None:
                out.append(cur)
            continue
        if cur is None or not isinstance(ev, tuple):
            continue
        key = {"n": "name", "c": "city", "t": "trade", "s": "team", "r": "rating"}.get(ev[1])
        if key:
            cur[key] = t
    return [r for r in out if "name" in r]


def parse_buildregister(html):
    out, cur = [], None
    for ev, t in _events(html):
        if ev == "OPEN":
            cur = {} if t == "article" else None
            if cur is not None:
                out.append(cur)
            continue
        if cur is None:
            continue
        tag, cls, dk = ev
        if tag == "h2":
            cur["name"] = t
        elif dk in ("city", "trade"):
            cur[dk] = t
        elif tag == "p" and "Team of" in t:
            m = re.search(r"Team of (\d+).*rated ([\d.]+)", t)
            if m:
                cur["team"], cur["rating"] = m.group(1), m.group(2)
    return [r for r in out if "name" in r]


_LABELS = {"Firm": "name", "Location": "city", "Speciality": "trade", "Staff": "team", "Score": "rating"}


def parse_localpros(html):
    out, cur, label = [], None, None
    for ev, t in _events(html):
        if ev == "OPEN":
            cur = {} if t == "dl" else None
            if cur is not None:
                out.append(cur)
            continue
        if cur is None:
            continue
        if ev[0] == "dt":
            label = _LABELS.get(t)
        elif ev[0] == "dd" and label:
            cur[label] = t
            label = None
    return [r for r in out if "name" in r]


SITES = {
    "tradeboard": {"parser": parse_tradeboard, "priority": 1},
    "buildregister": {"parser": parse_buildregister, "priority": 2},
    "localpros": {"parser": parse_localpros, "priority": 3},
}
