"""Refresh the gallery snapshot from the guild's public Pictures/year/event folders."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen
from html import unescape
import json
import re

PICTURES = {"id": "0B-0cqSoUVWDObmFfb2hDN3Rsbmc", "key": "0-z_IF7DKQJbI-3VQwrq68HQ"}
SNAPSHOT = Path(__file__).resolve().parents[1] / "content/gallery.json"
YEAR = re.compile(r"(?:19|20)\d{2}(?:[-–](?:19|20)\d{2})?|Earlier photos")


def listing(folder):
    params = {"id": folder["id"]}
    if folder.get("key"):
        params["resourcekey"] = folder["key"]
    url = "https://drive.google.com/embeddedfolderview?" + urlencode(params)
    with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=25) as response:
        page = response.read().decode("utf-8")
    if 'class="flip-entries"' not in page:
        raise ValueError(f"Google Drive did not return the public listing for {folder['id']}")
    blocks = page.split('class="flip-entry"')[1:]
    if len(blocks) != page.count('id="entry-'):
        raise ValueError(f"Unrecognized Drive entries in {folder['id']}")
    entries = []
    for block in blocks:
        file_id = re.search(r'\bid="entry-([^"]+)"', block)[1]
        href = unescape(re.search(r'<a href="([^"]+)"', block)[1])
        name = unescape(re.search(r'<div class="flip-entry-title">(.*?)</div>', block, re.S)[1])
        is_folder = "/drive/folders/" in href
        is_image = re.search(r'(?:/type/image/|alt="[^"]*\bImage")', block, re.I)
        if is_folder or is_image:
            item = {"id": file_id, "name": name, "folder": is_folder}
            keys = parse_qs(urlparse(href).query).get("resourcekey")
            if keys:
                item["key"] = keys[0]
            entries.append(item)
    return entries


def photo_ids(snapshot):
    return {p["id"] for y in snapshot["years"] for e in y["events"] for p in e["photos"]}


def sync(previous):
    years = [f for f in listing(PICTURES) if f["folder"] and YEAR.fullmatch(f["name"])]
    years.sort(key=lambda f: int(f["name"][:4]) if f["name"][:4].isdigit() else 0, reverse=True)
    old_events = {}
    old_photos = {}
    for year in previous["years"]:
        for order, event in enumerate(year["events"]):
            old_events[year["name"], event["name"]] = (order, event)
            if "id" in event:
                old_events[event["id"]] = (order, event)
            old_photos.update((p["id"], p) for p in event["photos"])
    excluded = set(previous["excluded"])
    result = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for year, children in zip(years, pool.map(listing, years)):
            events = []
            for folder in children:
                if folder["folder"]:
                    position, old = old_events.get(folder["id"], old_events.get((year["name"], folder["name"]), (float("inf"), {})))
                    events.append((position, folder["name"].casefold(), folder, old))
            events.sort(key=lambda e: (e[0], e[1]))
            next_events = []
            for (_, _, folder, old), files in zip(events, pool.map(listing, [e[2] for e in events])):
                old_order = {p["id"]: i for i, p in enumerate(old.get("photos", []))}
                files.sort(key=lambda f: (old_order.get(f["id"], float("inf")), f["name"].casefold(), f["id"]))
                photos = []
                for f in files:
                    if f["folder"] or f["id"] in excluded:
                        continue
                    p = {"id": f["id"]}
                    if f.get("key"):
                        p["key"] = f["key"]
                    metadata = old_photos.get(f["id"], {})
                    for key in ("width", "height", "source"):
                        if key in metadata:
                            p[key] = metadata[key]
                    photos.append(p)
                if photos or old.get("after"):
                    event = {"name": folder["name"], "id": folder["id"]}
                    for key in ("intro", "after"):
                        if key in old:
                            event[key] = old[key]
                    event["photos"] = photos
                    next_events.append(event)
            if next_events:
                result.append({"name": year["name"], "events": next_events})
    return {"excluded": previous["excluded"], "years": result}


if __name__ == "__main__":
    saved = json.loads(SNAPSHOT.read_text())
    updated = sync(saved)
    # Recheck missing photos in case Drive served a partial folder listing.
    if photo_ids(saved) - photo_ids(updated) and sync(saved) != updated:
        raise ValueError("Drive returned inconsistent album listings. Keeping the saved gallery.")
    if updated != saved:
        temporary = SNAPSHOT.with_suffix(".tmp")
        temporary.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        temporary.replace(SNAPSHOT)
