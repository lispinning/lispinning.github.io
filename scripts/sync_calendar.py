"""Refresh the static calendar from the guild's public Google and published calendars."""
import json
import re
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

import recurring_ical_events
from icalendar import Calendar

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/calendar"
GOOGLE_FEED = "https://calendar.google.com/calendar/ical/ssgliweb%40gmail.com/public/basic.ics"
EASTERN = ZoneInfo("America/New_York")


def local(value):
    if isinstance(value, datetime):
        return (value if value.tzinfo else value.replace(tzinfo=EASTERN)).astimezone(EASTERN)
    return value


def occurrences(calendar, source, until):
    series = {str(e["UID"]) for e in calendar.walk("VEVENT")
              if any(field in e for field in ("RRULE", "RDATE", "RECURRENCE-ID"))}
    for item in recurring_ical_events.of(calendar).between(date(2021, 1, 1), until):
        uid = str(item["UID"])
        if uid in series:
            # A moved occurrence keeps the identity of its original slot.
            slot = local(item.decoded("RECURRENCE-ID")).isoformat()
            uid = f"{uuid5(NAMESPACE_URL, uid + '/' + slot)}@ssgli"
        title = str(item.get("SUMMARY", "Guild event")).strip()
        status = str(item.get("STATUS", "CONFIRMED")).lower()
        if re.match(r"cancel+ed\b", title, re.I):
            status = "cancelled"
        start, end = (local(item.decoded(key)) for key in ("DTSTART", "DTEND"))
        url = str(item.get("URL", ""))
        yield dict(uid=uid, title=title, start=start.isoformat(), end=end.isoformat(),
                      allDay=not isinstance(start, datetime),
                      timeUnspecified=str(item.get("X-SSGLI-TIME-UNSPECIFIED", "")).upper() == "TRUE",
                      location=str(item.get("LOCATION", "")).strip(), status=status,
                      url=url if url.startswith(("https://", "http://")) else "", source=source)


def sync():
    with urlopen(GOOGLE_FEED, timeout=30) as response:
        google = Calendar.from_ical(response.read())
    published = Calendar.from_ical((ROOT / "calendar/published.ics").read_bytes())
    until = date(datetime.now(EASTERN).year + 3, 1, 1)
    records = []
    seen = set()
    google_starts = {}
    for source, calendar in (("google", google), ("published", published)):
        for record in occurrences(calendar, source, until):
            label = re.sub(r"^cancel+ed\b", "", record["title"].casefold())
            title = re.sub(r"[^\w]+", " ", label.replace("&", " and ")).strip()
            start = record["start"]
            day_key = (title, start[:10])
            exact_key = (title, start, record["end"], record["location"].casefold())
            if exact_key in seen:
                continue
            seen.add(exact_key)
            if source == "google":
                google_starts.setdefault(day_key, set()).add(start)
            elif day_key in google_starts and (record["timeUnspecified"] or start in google_starts[day_key]):
                continue
            records.append(record)
    records.sort(key=lambda record: (record["start"], record["title"], record["uid"]))
    javascript = "window.guildCalendarEvents = " + json.dumps(records, ensure_ascii=False, indent=2) + ";\n"
    destination = OUTPUT / "events.js"
    if not destination.exists() or destination.read_text(encoding="utf-8") != javascript:
        temp = NamedTemporaryFile(dir=OUTPUT, delete=False)
        path = Path(temp.name)
        try:
            with temp:
                temp.write(javascript.encode())
            path.chmod(0o644)
            path.replace(destination)
        finally:
            path.unlink(missing_ok=True)
    print(f"Synced {len(records)} events through {until.year - 1}.")


if __name__ == "__main__":
    sync()
