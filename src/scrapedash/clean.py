"""Normalise and dedupe records."""
import re

_SUFFIX = re.compile(r"\b(ltd|limited|llc|inc|co)\.?$", re.I)
_SMALL = {"and", "of", "the"}


def norm_name(raw):
    s = re.sub(r"\s+", " ", raw or "").strip().replace("&", "and")
    s = _SUFFIX.sub("", s).strip(" ,.")
    words = []
    for w in s.split(" "):
        words.append(w.lower() if w.lower() in _SMALL else w.capitalize())
    return " ".join(words)


def key_for(rec):
    return re.sub(r"[^a-z0-9]", "", rec["name"].lower())


def clean_record(raw, source):
    """Return a cleaned record or None when unusable."""
    name = norm_name(raw.get("name"))
    if not name:
        return None
    try:
        team = int(re.sub(r"\D", "", raw.get("team", "")) or 0) or None
    except ValueError:
        team = None
    m = re.search(r"\d+(\.\d+)?", raw.get("rating", "") or "")
    rating = float(m.group()) if m else None
    if rating is not None and not 0 <= rating <= 5:
        rating = None
    return {
        "name": name,
        "city": (raw.get("city") or "").strip().title(),
        "trade": (raw.get("trade") or "").strip().title(),
        "team": team,
        "rating": rating,
        "source": source,
    }


def dedupe(records, priority):
    """Merge records sharing a key. Highest-priority site (lowest number) wins
    each field; gaps are filled from other sites. Returns (rows, stats)."""
    groups = {}
    for r in records:
        groups.setdefault(key_for(r), []).append(r)
    rows, dups = [], 0
    for k in sorted(groups):
        g = sorted(groups[k], key=lambda r: priority.get(r["source"], 99))
        merged = dict(g[0])
        for other in g[1:]:
            for f in ("city", "trade", "team", "rating"):
                if merged.get(f) in (None, ""):
                    merged[f] = other.get(f)
        merged["sources"] = "|".join(sorted({r["source"] for r in g}))
        merged["seen"] = len(g)
        dups += len(g) - 1
        rows.append(merged)
    return rows, {"in": len(records), "out": len(rows), "duplicates_removed": dups}
