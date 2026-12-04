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

Manage the gallery in the guild’s [Pictures folder](https://drive.google.com/drive/folders/0B-0cqSoUVWDObmFfb2hDN3Rsbmc?resourcekey=0-z_IF7DKQJbI-3VQwrq68HQ). Create a year folder such as `2026`, then an event folder inside it and add the photos there. The gallery reads those folders from Google Drive each time a visitor opens the page. Make published folders and photos viewable by anyone with the link.

To describe a year or event, add or edit `description.txt` in that folder. Use plain text, blank lines between paragraphs, and full URLs for links. The gallery also accepts a differently named text file when it is the folder’s only `.txt` file. Keep unpublished images in `Pictures/other photos (not published)`.

The gallery reads the newest year first, then loads older years in the background. Manage photos and descriptions entirely in Drive. If you edit `scripts/gallery_feed.gs`, publish a new version of the existing [guild gallery reader deployment](https://script.google.com/home/projects/1e6ggIS33X9cEb_mV7wQ85P-52AzbCPGwBz9LQ7C0A5kEATX4UtFeEa65/edit).

## Editing and future publication

Edit the HTML fragments in `content/`, then run `python3 scripts/build.py`. Keep the generated pages in Git. Shared layout is in the build script, presentation in `assets/styles/`, and browser interactions in `assets/js/`.

The GitHub Actions workflow syncs the calendar on pushes to `main`, on an hourly schedule, and on manual runs. It saves the updated calendar snapshot to `main` and publishes the generated pages.

## Sources

The guild information, gallery, archived programs, and downloadable form are from the [original guild site](https://lispinning.wordpress.com/). The membership form is dated 2022, so visitors are directed to the guild for current payment instructions.

Gallery photographs come from the original guild website, the guild’s Pictures archive, and [ann’s spinning guild album on Flickr](https://www.flickr.com/photos/purlingswine/albums/72157604182095225/). Baskervville and DM Sans are served locally with their licenses in `assets/fonts/`.
