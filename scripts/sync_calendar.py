"""Refresh the static calendar from the guild's public Google Calendar."""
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
GOOGLE_FEED = "https://calendar.google.com/calendar/ical/lispinning%40gmail.com/public/basic.ics"
EASTERN = ZoneInfo("America/New_York")
SNAPSHOT_PREFIX = "// Source: lispinning@gmail.com\nwindow.guildCalendarEvents = "


def local(value):
    if isinstance(value, datetime):
        return (value if value.tzinfo else value.replace(tzinfo=EASTERN)).astimezone(EASTERN)
    return value


def calendar_events(calendar, until):
    entries = calendar.walk("VEVENT")
    series = {str(e["UID"]) for e in entries
              if any(field in e for field in ("RRULE", "RDATE", "RECURRENCE-ID"))}
    recurring = Calendar()
    for entry in entries:
        if str(entry["UID"]) in series:
            recurring.add_component(entry)
        elif "DTSTART" in entry:
            yield entry
    # Expand the full history of each series, with a horizon for open-ended repeats.
    first_year = min((e.start.year for e in recurring.subcomponents if "DTSTART" in e),
                     default=until.year)
    if first_year < until.year:
        yield from recurring_ical_events.of(recurring).between(date(first_year, 1, 1), until)


def occurrences(calendar, until):
    for item in calendar_events(calendar, until):
        uid = str(item["UID"])
        title = str(item.get("SUMMARY", "")).strip()
        if "RECURRENCE-ID" in item:
            # A moved occurrence keeps the identity of its original slot.
            slot = local(item.decoded("RECURRENCE-ID")).isoformat()
            uid = f"{uuid5(NAMESPACE_URL, uid + '/' + slot)}@ssgli"
        status = str(item.get("STATUS", "CONFIRMED")).lower()
        if re.match(r"cancel+ed\b", title, re.I):
            status = "cancelled"
        start, end = local(item.start), local(item.end)
        url = str(item.get("URL", ""))
        yield dict(uid=uid, title=title, start=start.isoformat(), end=end.isoformat(),
                      allDay=not isinstance(start, datetime),
                      location=str(item.get("LOCATION", "")).strip(), status=status,
                      url=url if url.startswith(("https://", "http://")) else "")


def completed_events(snapshot, now):
    if not snapshot.startswith(SNAPSHOT_PREFIX):
        return {}
    records = json.loads(snapshot.removeprefix(SNAPSHOT_PREFIX).rstrip(";\n"))
    history = {}
    for event in records:
        if event["allDay"]:
            ended = date.fromisoformat(event["end"]) <= now.date()
        else:
            ended = datetime.fromisoformat(event["end"]) <= now
        if ended:
            history[event["uid"]] = event
    return history


def sync():
    now = datetime.now(EASTERN)
    with urlopen(GOOGLE_FEED, timeout=30) as response:
        calendar = Calendar.from_ical(response.read())
    destination = OUTPUT / "events.js"
    previous = destination.read_text(encoding="utf-8") if destination.exists() else ""
    # Google drops older events from the public feed. Preserve completed guild
    # events, while letting the calendar replace or withdraw upcoming events.
    events = completed_events(previous, now)
    for event in occurrences(calendar, date(now.year + 3, 1, 1)):
        if event["title"] and event["title"].casefold() != "busy":
            events[event["uid"]] = event
        else:
            events.pop(event["uid"], None)
    records = sorted(events.values(), key=lambda e: (e["start"], e["title"], e["uid"]))
    javascript = SNAPSHOT_PREFIX + json.dumps(records, ensure_ascii=False, indent=2) + ";\n"
    if previous != javascript:
        temp = NamedTemporaryFile(dir=OUTPUT, delete=False)
        path = Path(temp.name)
        try:
            with temp:
                temp.write(javascript.encode())
            path.chmod(0o644)
            path.replace(destination)
        finally:
            path.unlink(missing_ok=True)
    print(f"Synced {len(records)} guild calendar events, including history.")


if __name__ == "__main__":
    sync()
