# Sourab Mandal — Portfolio v2

A static GitHub Pages site. No build process or dependencies required.

## Deploy
1. Back up the existing repository and export any live Supabase content you wish to preserve. The supplied ZIP did not contain live database records.
2. Replace the old site files with the contents of this folder at the repository root. Delete obsolete config.js and old app.js (replace with this version).
3. In GitHub Pages settings select the deployment branch and root folder. Commit and push. Test the published site.
4. Review the copyright contributor names and registration details against the certificates before publishing. Raw certificates are intentionally not bundled to prevent accidental disclosure of personal or unpublished information.

## Security migration (manual, important)
This version removes browser password checks and all Supabase calls. It uses repository access controls for editing, not a web admin dashboard. The old database remains vulnerable if its anonymous-write policy is still active. In your Supabase SQL editor, after reviewing dependencies and backing up data, run:

```sql
alter table public.site_state enable row level security;
drop policy if exists "anon write" on public.site_state;
revoke insert, update, delete, truncate on public.site_state from anon;
```
Review any other permissive policies and grants. Rotate the previously exposed password anywhere it was reused. Remove secrets from repository history as appropriate. This package does not make live changes or migrate remote data.

## Edit content
- index.html: profile, experience, education, awards, research and contact.
- data.js: curated publications, copyright registrations and activities. These are public data, not credentials.
- styles.css: responsive styling, light/dark and print layouts.
- app.js: filters, citations, public ORCID augmentation and theme.
- assets/portrait.webp: supplied portrait, displayed at passport-style proportions.

The curated list works without the ORCID API. Live ORCID records are supplementary, self-reported, and may need manual review. Journal indexing and metrics are based on the supplied seminar record (checked 28 October 2026), not independently verified. The under-review RTL manuscript is omitted from the publication list. Existing live database tags and activities are not migrated; add any verified records to data.js manually.

Preview locally with `python -m http.server 8000` and open http://localhost:8000. Use Print / Save CV to generate a browser PDF of the portfolio; this is not a separately typeset CV.
