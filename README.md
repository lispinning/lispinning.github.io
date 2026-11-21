# Spinning Study Group of Long Island

Open `index.html` in a browser. The site runs from local files and can be served from the root of a GitHub Pages repository, including a project repository under a subpath.

## Editing

Edit the page fragments in `content/`. Run `python3 scripts/build.py` to rebuild the standalone HTML files at the repository root. The script uses the Python standard library. Keep both the source and generated pages in Git. Shared navigation, page titles, and footers are in the build script. Styles and browser interactions live in `assets/styles/` and `assets/js/`.

The homepage features the published December 15, 2026 meeting. To feature another meeting, update the date and details in `content/index.html`, including its ISO-format `data-event-date`, then rebuild. After that date the homepage displays the regular meeting pattern.

## Content

The public pages, gallery, and workshop archives were adapted from the [guild website](https://lispinning.wordpress.com/) in November 2026. The members’ page, membership directory, and Fleece Study 101 use the original password-protected pages. The live calendar, shared folders, and external albums use the guild’s original services.

The published annual membership fee is $25. The PDF supplied on the original website is dated 2022, so the membership page directs prospective members to the guild for current payment instructions.

Guild photographs are from the original website and its [gallery](https://lispinning.wordpress.com/gallery/). The homepage yarn-and-spindle still life was generated for this design. Baskervville and DM Sans are served locally with their licenses in `assets/fonts/`.
