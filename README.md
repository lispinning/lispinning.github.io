# Spinning Study Group of Long Island

Open `index.html` in a browser. The site covers visiting and joining, the calendar, photos, resources, and board contacts. The pages work from local files and under a GitHub Pages project path.

## Calendar

Manage events in the guild’s Google Calendar (`lispinning@gmail.com`). Set a guild event’s visibility to **Public** to show its name, date and location on the site. The homepage banner, agenda and month view all read the same calendar snapshot. The banner shows the first ongoing or upcoming event in Eastern time and skips cancellations.

To refresh the local snapshot, use Python 3.9 or later:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/calendar-requirements.txt
.venv/bin/python scripts/sync_calendar.py
```

Reload the page after syncing. The sync updates `assets/calendar/events.js` from Google and keeps completed guild events as history. The initial history came from a guild calendar export after the migration. Google limits the dates in its public feed, so corrections to events that have aged out of the feed also need to be made in the saved history. Future events always come from the current feed. If the fetch fails, the previous snapshot remains available.

## Gallery

Add photos to the event folder inside the appropriate year in the guild’s [Pictures folder](https://drive.google.com/drive/folders/0B-0cqSoUVWDObmFfb2hDN3Rsbmc?resourcekey=0-z_IF7DKQJbI-3VQwrq68HQ). Gallery photos and folders must be viewable by anyone with the link. The hourly build reads that folder structure and serves thumbnails and full-size views from Drive. A failed folder lookup leaves the last successful snapshot available.

Only year and year-range folders are published. Keep other images in `Pictures/other photos (not published)`.

Run `python3 scripts/sync_gallery.py` followed by `python3 scripts/build.py` to refresh a local copy. The snapshot in `content/gallery.json` also stores the established photo order, event introductions, Flickr credits, and IDs of duplicate files omitted from the public gallery.

## Editing and future publication

Edit the HTML fragments in `content/`, then run `python3 scripts/build.py`. Keep the generated pages in Git. Shared layout is in the build script, presentation in `assets/styles/`, and browser interactions in `assets/js/`.

The GitHub Actions workflow syncs the calendar and gallery on pushes to `main`, on an hourly schedule, and on manual runs. It saves updated snapshots to `main` and publishes the generated pages.

## Sources

The guild information, gallery, archived programs, and downloadable form are from the [original guild site](https://lispinning.wordpress.com/). The membership form is dated 2022, so visitors are directed to the guild for current payment instructions.

Gallery photographs come from the original guild website, the guild’s Pictures archive, and [ann’s spinning guild album on Flickr](https://www.flickr.com/photos/purlingswine/albums/72157604182095225/). Baskervville and DM Sans are served locally with their licenses in `assets/fonts/`.
