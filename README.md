# Sourab Mandal — Website V4

## Deploy (recommended: GitHub Desktop or Git CLI)
Back up the existing repository. Extract this ZIP into the repository root, preserving `.git`. Include the hidden `.github/workflows/sync-orcid.yml` and `.nojekyll` files. Delete obsolete `config.js` and unused legacy files. Commit and push to `main`.

In GitHub Settings → Pages, choose **GitHub Actions** as the source (required for the included workflow). In Settings → Actions → General, ensure Actions is enabled and repository policy allows the workflow to write contents. In Actions → Synchronize academic website, select Run workflow on main. Check both sync and deploy jobs. The workflow runs on pushes to main, manually, and every six hours; scheduled runs can be delayed. It commits generated data and deploys directly so a token-generated commit does not have to trigger a separate Pages build. No secrets or paid APIs are needed for the public ORCID endpoint, provided it accepts unauthenticated requests.

## Edit once
- `data/events.json`: add news, appointments, awards or events. Each object needs a unique `id`, `title`, ISO `date` (YYYY, YYYY-MM or YYYY-MM-DD; empty if unknown), `category`, `description`, `url` (relative site page), and optional `pinned: true`.
- `data/copyrights.json`: add `title`, `registration`, `date` (YYYY-MM-DD), `contributors`.
- `data/publications.json`: manually curated papers. The ORCID merge preserves curated entries even if absent from ORCID; remove a curated entry here if desired.
- Run `python scripts/sync_orcid.py --offline` to regenerate local preview data without internet. Do not hand-edit generated `data.js`, `data/snapshot.json` or `feed.xml`.
- Profile, education and experience remain in their HTML pages; update the repeated profile sidebar if those change. For an appointment/award to appear in news, add an event entry. Undated events appear in archive, not recent news unless pinned.

## Synchronization behavior
The public works endpoint is checked for new and changed publication records. DOI, ORCID put-code and normalized titles are used for deduplication. Publication dates stay distinct from the date a record was discovered. Newly discovered records after the first successful sync receive a 30-day indicator in the archive. DOI/year/type changes produce an announcement; title corrections update the listing without a new announcement. Removed ORCID-only records disappear after a successful fetch; curated records remain. Failed requests preserve the cached snapshot and show cached/not-synced status. The first sync establishes a baseline, not a flood of new announcements. Public affiliations and private records are not automatically imported; verify changes manually. No automatic scraping of government events.

## Security / privacy
No admin password or Supabase dependency. Independently revoke old anonymous-write database policies and rotate previously exposed passwords. Original copyright PDFs are not included. Verify registration details and journal metrics before publishing. No private data should be committed.

## V5 Classical Academic Edition

V5 replaces the presentation layer with a traditional navy masthead, grouped navigation, passport-style portrait, dated news panel, academic timelines and a conceptual research illustration. The V4 data, Python synchronization and deployment workflow are retained. Upload the entire package (including `.github`) or replace the HTML, CSS, app.js and icon files in an existing V4 checkout; retaining the current generated data files avoids overwriting newer synchronized records. GitHub Pages must remain set to GitHub Actions.
