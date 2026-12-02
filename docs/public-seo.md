# Public SEO foundation

The public site generator now publishes nine canonical informational URLs, including distribution, methodology, and model limitations. Public pages describe recorded observations; they do not establish predictive accuracy.

## Review before deployment

Run from the repository root:

    python3 -m unittest discover -s tests -p test_public_site.py
    python3 -m py_compile scripts/build-public-site.py
    preview=$(mktemp -d)
    python3 scripts/build-public-site.py "$preview"
    echo "$preview"

The optional GOLDENKEF_ROUND_VIEW environment variable points to a JSON fixture for offline tests. Production defaults to /var/lib/luckyjet-history/round-view.json. The generator does not access the SQLite history database directly.

Check that the actual nginx document root and static routes serve the generated HTML, CSS and assets, including the three new paths. Confirm the existing generator invocation and cadence on the server; update.sh does not currently deploy or invoke this generator. Do not overwrite the production directory until the static root, permissions, rollback and routing are verified. The account and application behavior are not changed; the generated app shell has a noindex directive. noindex is not an access control.

Once deployed, verify HTTP 200, canonicals, robots.txt, sitemap.xml and indexing via Google Search Console. Sitemap submission is not an indexing guarantee.

## Follow-up

A daily historical archive requires independently verifying the external collector schema, time zone, completeness, permission to publish, read-only access, retention and production scheduling. The currently published JSON contains only the latest 100 observations and is not enough to reconstruct dates. Do not generate empty date pages or publish invented data.

Before any broader distribution of the project, verify applicable legal restrictions and correct the simulation's incomplete accounting. Do not represent simulated balances or random targets as actual returns or validated predictions.
