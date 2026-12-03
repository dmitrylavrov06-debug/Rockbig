# Content and measurement plan

The initial Russian-language informational topics are editorial hypotheses, not measured search demand. No search-volume, ranking or competitor figures have been verified.

| Page | Informational questions |
| --- | --- |
| /statistics/ | What does historical statistics describe? |
| /history/ | What is recorded in a historical dataset? |
| /records/ | What is a sample maximum? |
| /distribution/ | How are observations distributed across intervals? |
| /methodology/ | What is the data source and how is completeness assessed? |
| /model-accuracy/ | How can predictive accuracy be tested independently? |
| /mean-median/ | How do mean and median differ? |
| /sample-quality/ | How can missing and duplicated observations affect statistics? |
| /randomness/ | What is the gambler's fallacy? |

Before publication, review source claims, examples, independence, limitations, applicable laws and publication rights. Never present simulated gains as real money, imply guaranteed prediction, or create thin variations of articles solely to manipulate search results.

## Private measurement

After Search Console access is configured, select the Performance report for Web search, a consistent period and filters, then export an English CSV table of queries, pages or dates. The report accepts the headers Top queries, Top pages, Date, Dates, Query or Page plus Clicks, Impressions and Position.

    python3 scripts/seo-report.py /private/Queries.csv /private/query-report.html

Open the local HTML file in a browser. Use a different output filename each time. Keep exports and reports outside the repository and web document root. No account credentials, external analytics scripts or automatic API access are required. The tool does not retrieve live search data. It calculates click-through rate and approximate impression-weighted position over exported rows only; suppressed or truncated rows can make this differ from property totals. Never combine different dimension exports to calculate a total. Localized CSV headers must be converted to the supported English headers first.

Google documentation:
- https://support.google.com/webmasters/answer/12919797
- https://support.google.com/webmasters/answer/7042828
- https://developers.google.com/search/docs/fundamentals/creating-helpful-content
