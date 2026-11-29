"""Refresh the static calendar from the guild's public Google and published calendars."""
import json
import re
from contextlib import ExitStack
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

import recurring_ical_events
from icalendar import Calendar, Event

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/calendar"
GOOGLE_FEED = "https://calendar.google.com/calendar/ical/ssgliweb%40gmail.com/public/basic.ics"
EASTERN = ZoneInfo("America/New_York")
UTC = timezone.utc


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
        record = dict(uid=uid, title=title, start=start.isoformat(), end=end.isoformat(),
                      allDay=not isinstance(start, datetime),
                      timeUnspecified=str(item.get("X-SSGLI-TIME-UNSPECIFIED", "")).upper() == "TRUE",
                      location=str(item.get("LOCATION", "")).strip(), status=status,
                      url=url if url.startswith(("https://", "http://")) else "", source=source)

        # Build a public, flattened event without attendees, meeting notes or alarms.
        event = Event()
        event.add("uid", uid)
        stamp = item.get("LAST-MODIFIED") or item.get("CREATED")
        if not stamp and source == "published":
            stamp = item.get("DTSTAMP")
        # Google rewrites DTSTAMP on every export. Use a stable fallback if needed.
        event.add("dtstamp", stamp.dt if stamp else datetime(1970, 1, 1, tzinfo=UTC))
        event.add("summary", title)
        for key, value in (("dtstart", start), ("dtend", end)):
            event.add(key, value.astimezone(UTC) if isinstance(value, datetime) else value)
        event.add("status", status.upper())
        if record["location"]:
            event.add("location", record["location"])
        if record["url"]:
            event.add("url", record["url"])
        if record["timeUnspecified"]:
            event.add("x-ssgli-time-unspecified", "TRUE")
        yield record, event


def sync():
    with urlopen(GOOGLE_FEED, timeout=30) as response:
        google = Calendar.from_ical(response.read())
    published = Calendar.from_ical((ROOT / "calendar/published.ics").read_bytes())
    until = date(datetime.now(EASTERN).year + 3, 1, 1)
    combined = Calendar()
    combined.add("version", "2.0")
    combined.add("prodid", "-//SSGLI//Guild Calendar//EN")
    combined.add("x-wr-calname", "Spinning Study Group of Long Island")
    combined.add("x-wr-timezone", "America/New_York")
    rows = []
    seen = set()
    google_starts = {}
    for source, calendar in (("google", google), ("published", published)):
        for record, event in occurrences(calendar, source, until):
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
            rows.append((record, event))
    rows.sort(key=lambda pair: (pair[0]["start"], pair[0]["title"], pair[0]["uid"]))
    for _, event in rows:
        combined.add_component(event)
    records = [record for record, _ in rows]
    javascript = "window.guildCalendarEvents = " + json.dumps(records, ensure_ascii=False, indent=2) + ";\n"
    # Stage both complete outputs before replacing either. An unavailable upstream
    # feed or invalid input leaves the previous snapshot in place.
    staged = []
    with ExitStack() as cleanup:
        for name, data in (("events.js", javascript.encode()), ("guild.ics", combined.to_ical())):
            destination = OUTPUT / name
            if destination.exists() and destination.read_bytes() == data:
                continue
            with NamedTemporaryFile(dir=OUTPUT, delete=False) as temp:
                path = Path(temp.name)
                cleanup.callback(path.unlink, missing_ok=True)
                temp.write(data)
            path.chmod(0o644)
            staged.append((path, destination))
        for path, destination in staged:
            path.replace(destination)
    print(f"Synced {len(records)} events through {until.year - 1}.")


if __name__ == "__main__":
    sync()
