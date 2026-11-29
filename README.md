# Spinning Study Group of Long Island

Open `index.html` in a browser. Four static pages cover visiting and joining, the calendar, photos, and resources. All four work from local files and under a GitHub Pages project path.

## Calendar

Add future meetings and events to the guild’s Google Calendar (`ssgliweb@gmail.com`). Its public iCalendar feed supplies both the homepage banner and the calendar agenda. The banner shows the first ongoing or upcoming event in Eastern time and skips cancellations.

The Google feed’s latest event at migration was in 2024. Seven dates published separately on WordPress for 2026 are preserved in `calendar/published.ics`. Dates published without times are shown without times. Both sources are merged into a single snapshot and calendar download. If a migrated event is moved or renamed in Google Calendar, remove its old entry from the supplement.

To refresh the local snapshot, use Python 3.9 or later:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/calendar-requirements.txt
.venv/bin/python scripts/sync_calendar.py
```

Reload the page after syncing. The public feed needs no API key. The sync expands recurring events from 2021 through the next two full calendar years and writes `assets/calendar/events.js` and `assets/calendar/guild.ics`. A failed fetch leaves the last successful snapshot available.

## Editing and future publication

Edit the four HTML fragments in `content/`, then run `python3 scripts/build.py`. Keep the generated pages in Git. Shared layout is in the build script, presentation in `assets/styles/`, and browser interactions in `assets/js/`.

When ready to deploy to GitHub, choose **GitHub Actions** as the repository’s Pages source. The included workflow syncs the calendar and builds the site on pushes to `main`, on an hourly schedule, and on manual runs. It publishes the four pages and public assets. Local files retain their last local sync.

## Sources

The guild information, gallery, archived programs, and downloadable form are from the [original guild site](https://lispinning.wordpress.com/). The members’ page, membership directory, and Fleece Study 101 link to the guild’s password-protected originals. The membership form is dated 2022, so visitors are directed to the guild for current payment instructions.

The homepage still life was generated for this design. Guild photographs come from the original website and its gallery. Baskervville and DM Sans are served locally with their licenses in `assets/fonts/`.
