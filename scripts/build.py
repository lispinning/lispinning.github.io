"""Build the static pages from the shared layout and content fragments."""
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GUILD = "Spinning Study Group of Long Island"
PAGES = {
    "index": ("Home", "A community of handspinners on Long Island since 1976.", ""),
    "about": ("Our guild", "Fifty years of sharing the craft of handspinning on Long Island.", "Discover the guild"),
    "visit": ("Plan your first visit", "Meet other spinners at Sachem Public Library in Holbrook.", "Discover the guild"),
    "join": ("Join the guild", "Membership in the Spinning Study Group of Long Island.", "Discover the guild"),
    "calendar": ("Meetings & events", "Our calendar of programs, workshops, demonstrations, and fiber festivals.", "Gatherings"),
    "meetings": ("Meetings & workshops", "Program dates, meeting rooms, and the evening schedule.", "Gatherings"),
    "happenings": ("Regional fiber happenings", "Fiber festivals, open houses, and other events of interest.", "Gatherings"),
    "events": ("Events & festivals", "Places the guild has gathered to demonstrate handspinning.", "Gatherings"),
    "past-events": ("Past events & festivals", "Demonstrations, fairs, and festivals from the guild archive.", "Guild archive"),
    "past-meetings": ("Past meetings & workshops", "Programs and workshop notes from earlier guild meetings.", "Guild archive"),
    "members": ("Members’ page", "Member services and access to the guild’s protected materials.", "Member resources"),
    "gallery": ("The guild in pictures", "Meet the spinners and see the work from meetings, retreats, and demonstrations.", "Photo gallery"),
    "resources": ("Guild resources", "Tools, techniques, and study groups for handspinners.", "Fiber arts"),
    "links": ("Spinning guides & links", "The guild’s collection of fiber preparation and spinning resources.", "Member resources"),
    "overview": ("The Explorers Group", "A closer look at the fibers we spin.", "Fiber studies"),
    "explorers-schedule": ("Explorers meeting schedule", "Breed selections and past gatherings at the Brush Barn.", "Fiber studies"),
    "explorers-sharing": ("Explorers’ shared projects", "Notes and discoveries from the Explorers Group.", "Fiber studies"),
    "ssgli-rental-equipment-inventory": ("Guild equipment rentals", "Wheels, carders, combs, and accessories in the guild’s rental inventory.", "Member resources"),
    "classified-ads": ("Classified ads", "How to list fiber-related equipment with the guild.", "Member resources"),
    "instruction": ("Private instruction", "Learning to spin with a guild member.", "Member resources"),
    "2020-membership-list": ("Membership list", "The guild’s protected membership directory.", "Member resources"),
    "fleece-study-101": ("Fleece Study 101", "Access the original password-protected fleece study.", "Fiber studies"),
    "archive": ("The guild archive", "Workshop notes, outings, and stories from the guild’s earlier years.", "Guild history"),
    "2017-rhinebeck-bus-trip-info": ("Rhinebeck bus trip", "The guild’s October 2017 trip to the Sheep and Wool Festival.", "Guild archive · 2017"),
    "tour-de-fleece-2016": ("Tour de Fleece", "The guild’s 2016 spinning challenge.", "Guild archive · 2016"),
    "workshops": ("Spring spinning workshop", "Two days of spinning with Patsy Zawistoski.", "Guild archive · 2016"),
    "acid-dyeing-workshop": ("Acid dyeing workshop", "Workshop notes and members’ hand-dyed yarns.", "Guild archive · 2015"),
    "blending": ("Blending fibers", "The Explorers Group’s fiber blending notes.", "Guild archive"),
    "spring-workshop-info": ("Spring workshop with Carol Rhoades", "Intermediate spinning and spinning for knitting.", "Guild archive · 2013"),
    "about-2012": ("The guild in 2012", "A look back at the guild’s earlier home in Smithtown.", "Guild archive · 2012"),
    "directions-2012": ("Smithtown directions", "An archived map from the original guild website.", "Guild archive · 2012"),
}
GROUPS = [
    ("Our guild", ["about", "visit", "join", "archive"]),
    ("Meetings & events", ["calendar", "meetings", "happenings", "events", "past-meetings", "past-events"]),
    ("The Explorers Group", ["overview", "explorers-schedule", "explorers-sharing", "blending", "fleece-study-101"]),
    ("Guild resources", ["resources", "links", "members", "ssgli-rental-equipment-inventory", "instruction", "classified-ads", "2020-membership-list"]),
]
TOP = [("about", "Our guild"), ("calendar", "Meetings & events"), ("gallery", "Gallery"), ("resources", "Resources")]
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
    nav = ''.join(link(k, name, slug) for k, name in TOP)
    return f"""<a class="skip" href="#main">Skip to content</a><div class="selvedge"></div>
<header class="site-header"><div class="wrap header-row">{brand()}
<button type="button" id="menu-toggle" hidden aria-controls="site-nav" aria-expanded="false">{icon('menu')} Menu</button>
<nav class="nav" id="site-nav" aria-label="Main navigation">{nav}<a class="button primary nav-join" href="join.html">Join the guild</a></nav></div></header>"""

def footer():
    return f"""<footer class="footer"><div class="wrap footer-main"><div>{brand()}<p>Sharing the art of handspinning<br>on Long Island since 1976.</p></div>
<div><h2>Visit the guild</h2>{link('visit')}{link('calendar')}{link('join')}</div>
<div><h2>Explore</h2>{link('gallery','Photo gallery')}{link('members')}{link('archive','Guild archive')}</div>
<div><h2>Get in touch</h2><a href="mailto:lispinning@gmail.com">lispinning@gmail.com</a><a href="https://www.ravelry.com/groups/spinning-study-group-of-long-island">Ravelry</a><a href="https://www.facebook.com/pages/Spinning-Study-Group-of-Long-Island/155662727835986">Facebook</a></div></div>
<div class="wrap footer-bottom">Spinning Study Group of Long Island <span>Holbrook, New York</span></div></footer>"""

def interior(slug, fragment):
    title, description, category = PAGES[slug]
    heading = f'<header class="page-heading"><div class="wrap"><p class="eyebrow line">{escape(category)}</p><h1>{escape(title)}</h1></div></header>'
    if slug == 'gallery':
        return heading + f'<div class="wrap gallery-body"><p class="lead">{escape(description)}</p>{fragment}</div>'
    section, group = next(((name, pages) for name, pages in GROUPS if slug in pages), ("Guild history", ["archive", "past-meetings", "past-events", "gallery"]))
    nav = ''.join(link(k, active=slug) for k in group)
    return heading + f'<div class="wrap page-columns"><article class="prose">{fragment}</article><aside class="related"><h2>{escape(section)}</h2><nav aria-label="Related pages">{nav}</nav></aside></div>'

def build(slug, path):
    title, description, _ = PAGES[slug]
    content = re.sub(r'\{\{icon:(\w+)\}\}', lambda m: icon(m[1]), path.read_text(encoding="utf-8"))
    if slug != "index":
        content = interior(slug, content)
    doc_title = GUILD if slug == "index" else f"{title} | {GUILD}"
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(doc_title)}</title><meta name="description" content="{escape(description)}">
<meta name="theme-color" content="#62333c"><link rel="icon" href="assets/wheel.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/styles/site.css"><script src="assets/js/site.js" defer></script></head>
<body>{header(slug)}<main id="main">{content}</main>{footer()}</body></html>
"""
    (ROOT / f"{slug}.html").write_text(doc, encoding="utf-8")

if __name__ == "__main__":
    for file in sorted((ROOT / "content").glob("*.html")):
        build(file.stem, file)
