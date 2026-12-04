"""Build the static pages from the shared layout and content fragments."""
from html import escape
from pathlib import Path
from urllib.parse import urlencode
import json
import re

from sync_gallery import YEAR

ROOT = Path(__file__).resolve().parents[1]
GUILD = "Spinning Study Group of Long Island"
PAGES = {
    "index": ("Home", "A community of handspinners on Long Island since 1976."),
    "calendar": ("Calendar", "Programs, meetings, and fiber events from the guild calendar."),
    "gallery": ("Gallery", "Meet the spinners and see the work from meetings, retreats, and demonstrations."),
    "resources": ("Resources", "Guild equipment, spinning guides, member services, and workshop archives."),
    "board": ("Board", "Officers and email contacts for the Spinning Study Group of Long Island."),
}
ICONS = {
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h2m4 0h2"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    "pin": '<path d="M19.5 10c0 5-7.5 11.5-7.5 11.5S4.5 15 4.5 10a7.5 7.5 0 1 1 15 0Z"/><circle cx="12" cy="10" r="2.4"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/>',
    "form": '<path d="M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6"/>',
    "menu": '<path d="M3 6h18M3 12h18M3 18h18"/>',
}

def icon(name):
    return f'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'

def link(slug, text=None, active=None):
    current = ' aria-current="page"' if slug == active else ''
    return f'<a href="{slug}.html"{current}>{escape(text or PAGES[slug][0])}</a>'

def brand():
    return '<a class="brand" href="index.html" aria-label="Spinning Study Group of Long Island home"><img src="assets/wheel.svg" alt="" width="60" height="50"><span>Spinning Study Group<small>of Long Island</small></span></a>'

def header(slug):
    nav = ''.join(link(page, active=slug) for page in PAGES if page != "index")
    return f"""<a class="skip" href="#main">Skip to content</a><div class="selvedge"></div>
<header class="site-header"><div class="wrap header-row">{brand()}
<button type="button" id="menu-toggle" hidden aria-controls="site-nav" aria-expanded="false">{icon('menu')} Menu</button>
<nav class="nav" id="site-nav" aria-label="Main navigation">{nav}<a class="button primary nav-join" href="index.html#visit">Visit &amp; join</a></nav></div></header>"""


def footer():
    return f"""<footer class="footer"><div class="wrap simple-footer">{brand()}
    <div><a href="mailto:lispinning@gmail.com">lispinning@gmail.com</a>
    <a href="assets/documents/ssgli-bylaws.pdf">Bylaws (PDF)</a>
    <a href="https://www.ravelry.com/groups/spinning-study-group-of-long-island">Ravelry</a>
    <a href="https://www.facebook.com/pages/Spinning-Study-Group-of-Long-Island/155662727835986">Facebook</a></div>
    </div></footer>"""


def gallery(fragment):
    snapshot = json.loads((ROOT / "content/gallery.json").read_text())
    links, sections = [], []
    number = 0
    for year in snapshot["years"]:
        if not YEAR.fullmatch(year["name"]):
            continue
        name = escape(year["name"])
        slug = name.replace("–", "-")
        links.append(f'  <a href="#gallery-{slug}">{name}</a>')
        parts = [f'<section id="gallery-{slug}" aria-labelledby="year-{slug}">\n<h2 id="year-{slug}">{name}</h2>']
        for event in year["events"]:
            parts.append(f'<h3>{escape(event["name"])}</h3>')
            if event.get("intro"):
                parts.append(event["intro"])
            cards = []
            for photo in event["photos"]:
                number += 1
                width = photo.get("width", 4096)
                full = drive_image(photo, width)
                thumb = drive_image(photo, min(640, width))
                dimensions = f' width="{width}" height="{photo["height"]}"' if "height" in photo else ""
                source = f' data-source="{escape(photo["source"], quote=True)}"' if "source" in photo else ""
                cards.append(f'  <a href="{full}"{source} aria-label="Open photo {number}"><img src="{thumb}"{dimensions} loading="lazy" decoding="async" alt=""></a>')
            if cards:
                parts.append('<div class="gallery-grid">\n' + '\n'.join(cards) + '\n</div>')
            if event.get("after"):
                parts.append(event["after"])
        sections.append('\n'.join(parts) + '\n</section>')
    return fragment.replace("{{year_links}}", '\n'.join(links)).replace("{{year_sections}}", '\n\n'.join(sections))


def drive_image(photo, width):
    params = {"id": photo["id"], "sz": f"w{width}"}
    if photo.get("key"):
        params["resourcekey"] = photo["key"]
    return "https://drive.google.com/thumbnail?" + escape(urlencode(params))


def build(slug):
    title, description = PAGES[slug]
    fragment = (ROOT / "content" / f"{slug}.html").read_text(encoding="utf-8")
    if slug == "gallery":
        fragment = gallery(fragment)
    content = re.sub(r'\{\{icon:(\w+)\}\}', lambda m: icon(m[1]), fragment)
    if slug != "index":
        heading = f'<header class="page-heading"><div class="wrap"><h1>{escape(title)}</h1></div></header>'
        if slug == "gallery":
            content = f'<div class="wrap gallery-body"><p class="lead">{escape(description)}</p>{content}</div>'
        else:
            content = f'<div class="wrap reading-page prose">{content}</div>'
        content = heading + content
    calendar_scripts = ""
    if slug in ("index", "calendar"):
        calendar_scripts = '<script src="assets/calendar/events.js" defer></script><script src="assets/js/calendar.js" defer></script>'
    doc_title = GUILD if slug == "index" else f"{title} | {GUILD}"
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(doc_title)}</title><meta name="description" content="{escape(description)}">
<meta name="theme-color" content="#62333c"><link rel="icon" href="assets/wheel.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/styles/site.css"><script src="assets/js/site.js" defer></script>{calendar_scripts}</head>
<body>{header(slug)}<main id="main">{content}</main>{footer()}</body></html>
"""
    (ROOT / f"{slug}.html").write_text(doc, encoding="utf-8")


if __name__ == "__main__":
    for slug in PAGES:
        build(slug)
