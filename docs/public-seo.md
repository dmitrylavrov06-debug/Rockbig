# Public SEO foundation

The public site generator now publishes twelve Russian public URLs and twenty-two localized informational URLs, including distribution, methodology, and model limitations. Public pages describe recorded observations; they do not establish predictive accuracy.

## Review before deployment

Run from the repository root:

    python3 -m unittest discover -s tests -p test_public_site.py
    python3 -m py_compile scripts/build-public-site.py
    preview=$(mktemp -d)
    python3 scripts/build-public-site.py "$preview"
    echo "$preview"

The optional GOLDENKEF_ROUND_VIEW environment variable points to a JSON fixture for offline tests. Production defaults to /var/lib/luckyjet-history/round-view.json. By default the generator does not access the SQLite history database. The optional historical archive uses a read-only connection.

Check that the actual nginx document root and static routes serve the generated HTML, CSS and assets, including the three new paths. Confirm the existing generator invocation and cadence on the server; update.sh does not currently deploy or invoke this generator. Do not overwrite the production directory until the static root, permissions, rollback and routing are verified. The account and application behavior are not changed; the generated app shell has a noindex directive. noindex is not an access control.

Once deployed, verify HTTP 200, canonicals, robots.txt, sitemap.xml and indexing via Google Search Console. Sitemap submission is not an indexing guarantee.

## Daily archive (opt-in)

After confirming publication rights, collector schema and a read-only database path, preview with:

    preview=$(mktemp -d)
    GOLDENKEF_HISTORY_DB=/home/jetcollector/history.db GOLDENKEF_ARCHIVE_DAYS=90 python3 scripts/build-public-site.py "$preview"

The archive includes up to 90 closed Kyiv calendar days by default (configurable from 1 to 366). Each day needs at least 100 distinct valid observations across 18 distinct local clock hours. These are initial engineering thresholds, not evidence that every round was collected. Identical duplicate rows within a day are collapsed; days with conflicting duplicates are excluded. Invalid timestamps, values below one, other source labels and the current day are excluded. Only aggregate counts, distribution and time bounds are published; no raw round IDs or predictions. The source label does not independently validate provenance.

The generator updates the sitemap and links from /history/. Obsolete generated date pages are removed on rebuild, including when archive mode is disabled; unrelated files are not intentionally touched. Always preview in a separate directory. If the database cannot be read, generation exits nonzero. Rebuild frequency, nginx nested routes, production permissions, full collector schema, data completeness and rights remain to be checked on the actual server. Do not use a production output directory for the first run. A full scan of the source-labelled rows is used to normalize timestamps correctly; measure database size and runtime before scheduling.

The currently published JSON contains only the latest 100 observations and is not enough to reconstruct dates. No archive is generated unless GOLDENKEF_HISTORY_DB is set. No scheduling is installed by this change.

Before any broader distribution of the project, verify applicable legal restrictions and correct the simulation's incomplete accounting. Do not represent simulated balances or random targets as actual returns or validated predictions.

## Isolated Ubuntu 24 preview and CI

From a checkout of the review branch, run:

    bash scripts/preview-public-site.sh

To opt in to the archive after verifying publication rights and the database:

    GOLDENKEF_HISTORY_DB=/home/jetcollector/history.db GOLDENKEF_ARCHIVE_DAYS=90 bash scripts/preview-public-site.sh

The preview script compiles Python, runs offline fixture tests, builds a fresh private temporary directory, verifies sitemap URLs, metadata, internal navigation and application noindex, then copies the repository assets. It prints the directory on success; it never modifies nginx, systemd or the live document root. Remove the temporary directory when review is complete. A failed build removes its temporary directory. The verifier checks generated HTML, not real HTTP responses or complete asset availability.

The GitHub Actions workflow public-seo.yml requests Ubuntu 24.04 and runs these checks using offline fixtures, with read-only repository permissions. Confirm a successful run on the final PR head before merging. A configured runner and enabled Actions are required.

Production publication remains separate: verify the actual nginx document root and nested routes, missing or externally installed assets, permissions, backups, and the current generator invocation. Do not replace the existing site with the preview blindly.

## Production readiness (read-only diagnostics)

Use a separate checkout or detached worktree of the review branch. On the Ubuntu server run:

    sudo bash scripts/check-public-deployment.sh

The script checks nginx configuration syntax, lists simple root/alias path candidates (not necessarily the domain's effective document root), selected unit states, known snapshot and asset availability, required collector columns via SQLite read-only mode, and public HTTPS status codes. It does not print tokens, raw rounds, full nginx configuration or credentials, and does not restart services. Review output before sharing. The script is diagnostic only: it neither identifies the effective virtual host unambiguously nor proves collector provenance or data completeness.

After checking those results, review the actual domain server block, effective routes, existing build schedule, assets and backup/rollback procedure locally. Do not merge or publish while these checks are unresolved.

## Search Console

Open https://search.google.com/search-console/ and add a Domain property named goldenkef.xyz. Copy the unique DNS TXT value provided by Google into the domain provider's DNS configuration and verify ownership. Keep the verification record. When the actual public sitemap returns HTTP 200 and matches the reviewed release, submit https://goldenkef.xyz/sitemap.xml in Sitemaps. Inspect the homepage and principal informational URLs. Verification, submission, crawling and indexing are separate steps; no indexing is guaranteed.

See [content and measurement plan](seo-content-and-measurement.md) for the informational topic map and private CSV reporting. The local report is not deployed to the public document root.

## History transparency and private audit

    python3 scripts/audit-history.py --db /home/jetcollector/history.db --snapshot /var/lib/luckyjet-history/round-view.json

The audit reads the database without changes and reports aggregate data-quality diagnostics. Its gap threshold is a diagnostic, not a count of missing rounds. The publisher removes the obsolete seeded profit field and no longer removes history based on losing cycles. Recent display windows retain up to 100 completed cycles and 20 settled virtual results regardless of outcome. Existing counters remain; old discarded records cannot be recovered from the snapshot. This is not a complete immutable evaluation journal. The Mini App labels the virtual balance and coverage and no longer substitutes a fixed record or payout when actual record data are absent. Forecast accuracy remains unverified. Back up snapshots before deployment and verify actual server code and service paths.

## Performance budget and production measurement

The public article stylesheet has been consolidated and the continuously animated background replaced by a static background. Narrow screens below 400 CSS pixels now use one-column cards; navigation touch targets have a minimum height of 44 pixels. The main visible images use high fetch priority and asynchronous decoding. Existing WebP assets are retained. The static verifier enforces an initial 64 KiB per public HTML file and 8 KiB for the article stylesheet, disallows external scripts on these pages, and checks image alt attributes and conflicting lazy loading. These are engineering budgets, not measured load times. The archive index may grow with the number of published dates; review the budget if the archive expands.

After deployment, use https://pagespeed.web.dev/ to check the homepage, statistics and a historical date page, separately for mobile and desktop. Good field Core Web Vitals thresholds at the 75th percentile: LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1. Lighthouse lab results are not equivalent to field results; real-user data may be unavailable. See https://web.dev/articles/vitals and https://developers.google.com/search/docs/appearance/core-web-vitals. No live performance values have been verified. Check actual nginx compression, cache headers and HTTP behavior before modifying production configuration; do not cache authenticated responses as public.

## International informational pages

Eleven existing informational articles have Ukrainian and English adaptations in scripts/public_translations.py. Russian URLs remain unchanged; translated URLs use /uk/<slug>/ and /en/<slug>/. Each article has its own canonical and three reciprocal hreflang references (ru, uk, en), and a visible language selector. All 34 fixed public URLs are included in the sitemap. Dated archive reports, live statistical snapshots, the account landing, profile, Mini App and bot are not translated in this release; localized articles link to the Russian source where relevant. Do not add hreflang to untranslated pages. No automatic locale redirect is installed. Review the translations and legal requirements before publication, and verify nginx serves the nested URLs. Reference: https://developers.google.com/search/docs/specialty/international/localized-versions

## Structured data

The generator includes one JSON-LD graph per public page. The homepage defines WebSite with the visible GOLDEN KEF site name and canonical domain; all public pages define WebPage (AboutPage for the project description) with their actual canonical URL, title, description, language and site identifier. Dated reports use WebPage, not Dataset, since this release does not publish an independently documented downloadable dataset. No fabricated ratings, offers, authors, dates or earnings are marked up. Account and app pages are excluded. The static verifier checks the exact JSON-LD structure against HTML metadata and tests deliberately incorrect language and rating fields. This is a local contract test, not a live Schema.org validation or a guarantee of rich results.

After deployment, validate representative pages with https://validator.schema.org/ and use https://search.google.com/test/rich-results for supported rich-result features. Google does not support site-name testing in Rich Results Test. References: https://developers.google.com/search/docs/appearance/site-names and https://developers.google.com/search/docs/appearance/structured-data/sd-policies.

## Private staging installation and daily timer (Ubuntu 24)

Run from the reviewed SEO branch as an ordinary user, not root:

    bash scripts/install-seo-staging.sh

This first-time installer runs the public-site tests, copies only required generator source and two public hero assets to ~/.local/share/goldenkef-seo/source, builds a verified private release, and installs user-level systemd unit files without enabling the timer. It refuses an existing installation. Archive and live snapshot inputs are disabled by default. It does not install system packages, change production services or nginx, or copy credentials. On a partial installation failure inspect the indicated dedicated paths before retrying; existing paths are not automatically removed.

The active staging build is ~/.local/share/goldenkef-seo/current. Each successful build atomically updates that symlink; a failed build preserves the last successful one. Older private release directories are retained for review, so periodically review disk usage and remove only unneeded releases, never the current release. No full application preview or production release is implied.

After checking data rights, schema, read-only access for the ordinary user and collector runtime, edit ~/.config/goldenkef-seo/stage.env to set GOLDENKEF_HISTORY_DB and (if approved) GOLDENKEF_ROUND_VIEW. No automatic permission changes are made.

To activate the daily private build (03:15 Europe/Kyiv):

    systemctl --user daemon-reload
    systemctl --user start goldenkef-seo-stage.service
    systemctl --user enable --now goldenkef-seo-stage.timer
    systemctl --user list-timers goldenkef-seo-stage.timer
    journalctl --user -u goldenkef-seo-stage.service -n 50 --no-pager

Alternatively use --enable-timer at first installation, with archive disabled initially. The user systemd manager must be running; unattended execution after logout depends on administrator-approved lingering. Persistent timers catch up when the user manager starts. The installer does not enable lingering. Disable using systemctl --user disable --now goldenkef-seo-stage.timer. Installed source is a copy, not automatically pulled from GitHub; review and reinstall/update it deliberately for future releases.

CI tests cover isolated staging build, atomic current symlink replacement and preservation on failure; shell syntax checks do not prove the timer can run on the actual server. The daily archive schedule is not a live statistics refresh mechanism. Real publication still requires the server diagnostic output and separate nginx routing review.

## Interactive educational statistics

The statistics, mean-median and distribution articles in Russian, Ukrainian and English now include an offline learning lab (nine URLs). A range input changes the last value of a fixed illustrative five-number sample. Mean, median, counts and interval shares update locally. The initial example remains visible without JavaScript; no live game feed, forecast, wagering recommendation, network request, analytics tracking or personal data is used. The chart is a native meter with numerical table values. CI checks arithmetic at all integer slider positions and tests events using a minimal mock DOM; this is not a real browser accessibility or performance audit. Review actual mobile rendering before release.

## Final pre-release review

The static verifier now checks unique titles and descriptions, one title element, viewport and UTF-8 declarations, all public-page local link targets, local stylesheets, and the two public hero images in assembled previews (--assets). It rejects missing targets and links using plain HTTP. It does not validate external HTTP responses, application API endpoints, every Mini App asset, or live server routes. Preview and staging verify assets before exposing the new private build. No production root or nginx config is altered.

Release gate: confirm latest CI success, human editorial/legal review including affiliate disclosures and data publication rights, actual server read-only diagnostic output, correct web root and rollback, then manually review a private build in a mobile browser. Keep the review branch separate from production until these checks pass. The daily private staging timer is not a live deployment or real-time data update. After a separately approved release verify HTTPS responses, nested paths, robots, sitemap, canonical, search console ownership and measured user performance. Do not represent any of these as verified merely because offline CI passes.
