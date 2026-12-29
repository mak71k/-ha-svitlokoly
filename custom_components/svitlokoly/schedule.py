"""Published schedules, never measurements of actual power."""
from datetime import datetime, timedelta, timezone
import re
from math import ceil
from zoneinfo import ZoneInfo

KYIV = ZoneInfo("Europe/Kyiv")
CODES = dict(yes="++", no="--", first="-+", second="+-", maybe="??", mfirst="?+", msecond="+?")
STATES = {"+": "no_outage", "-": "outage", "?": "possible", ".": "unknown"}


def parse(obj, now):
    if (obj.get("lastUpdateStatus") or {}).get("ok") is False:
        return {}
    today = now.astimezone(KYIV).date()
    groups = {}
    for key, rows in obj["fact"]["data"].items():
        day = datetime.fromtimestamp(int(key), KYIV).date()
        if day not in (today, today + timedelta(days=1)) or not isinstance(rows, dict):
            continue
        for name, row in rows.items():
            if not re.fullmatch(r"GPV\d{1,2}(?:\.\d{1,2})?", name) or not isinstance(row, dict):
                continue
            slots = "".join(CODES.get(row.get(str(h)), "..") for h in range(1, 25))
            if slots != "." * 48:
                groups.setdefault(name[3:], {})[day] = slots
    return groups


def evaluate(days, now):
    now = now.astimezone(timezone.utc)
    start = now.replace(minute=30 if now.minute >= 30 else 0, second=0, microsecond=0)
    def slot(t):
        local = t.astimezone(KYIV)
        return days.get(local.date(), "." * 48)[local.hour * 2 + local.minute // 30]

    status = slot(start)
    off = restore = None
    previous = status
    for step in range(1, 101):
        t = start + timedelta(minutes=30 * step)
        state = slot(t)
        if previous != "-" and state == "-" and off is None:
            off = t
        if previous == "-" and state == "+" and restore is None:
            restore = t
        if previous == "-" and state in ".?":
            break
        if off and restore:
            break
        previous = state
    return dict(status=STATES[status], next_off=off, restore=restore,
                minutes=ceil((off-now).total_seconds()/60) if off else None)
