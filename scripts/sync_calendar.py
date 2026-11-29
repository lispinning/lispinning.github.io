"""Refresh the static calendar from the guild's public Google Calendar."""
import json
import re
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

import recurring_ical_events
from icalendar import Calendar

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/calendar"
GOOGLE_FEED = "https://calendar.google.com/calendar/ical/lispinning%40gmail.com/public/basic.ics"
EASTERN = ZoneInfo("America/New_York")
# Public website labels for confirmed events when the feed supplies only “Busy”.
PUBLISHED_TITLES = {
    "m7v5dma61acpoev5gbgb0pnce4@google.com": "Form Nominating Committee",
    "ko7ijr676qeedqhbgvopppitgs@google.com": "Nominating Committee Presents their Slate",
}


def local(value):
    if isinstance(value, datetime):
        return (value if value.tzinfo else value.replace(tzinfo=EASTERN)).astimezone(EASTERN)
    return value


def occurrences(calendar, until):
    series = {str(e["UID"]) for e in calendar.walk("VEVENT")
              if any(field in e for field in ("RRULE", "RDATE", "RECURRENCE-ID"))}
    for item in recurring_ical_events.of(calendar).between(date(2021, 1, 1), until):
        uid = str(item["UID"])
        title = str(item.get("SUMMARY", "")).strip()
        if not title or title.casefold() == "busy":
            title = PUBLISHED_TITLES.get(uid, "Guild meeting")
        if uid in series:
            # A moved occurrence keeps the identity of its original slot.
            slot = local(item.decoded("RECURRENCE-ID")).isoformat()
            uid = f"{uuid5(NAMESPACE_URL, uid + '/' + slot)}@ssgli"
        status = str(item.get("STATUS", "CONFIRMED")).lower()
        if re.match(r"cancel+ed\b", title, re.I):
            status = "cancelled"
        start, end = (local(item.decoded(key)) for key in ("DTSTART", "DTEND"))
        url = str(item.get("URL", ""))
        yield dict(uid=uid, title=title, start=start.isoformat(), end=end.isoformat(),
                      allDay=not isinstance(start, datetime),
                      timeUnspecified=str(item.get("X-SSGLI-TIME-UNSPECIFIED", "")).upper() == "TRUE",
                      location=str(item.get("LOCATION", "")).strip(), status=status,
                      url=url if url.startswith(("https://", "http://")) else "", source="google")


def sync():
    until = date(datetime.now(EASTERN).year + 3, 1, 1)
    try:
        with urlopen(GOOGLE_FEED, timeout=30) as response:
            calendar = Calendar.from_ical(response.read())
    except HTTPError as error:
        if error.code not in (403, 404):
            raise
        print(f"The public guild calendar is unavailable (HTTP {error.code}).")
        records = None
    else:
        records = sorted(occurrences(calendar, until),
                         key=lambda event: (event["start"], event["title"], event["uid"]))
        print(f"Synced {len(records)} events through {until.year - 1}.")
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


if __name__ == "__main__":
    sync()
