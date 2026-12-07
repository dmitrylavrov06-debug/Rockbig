# Historical Aviator UI

The public route and shared Telegram shell show observed historical coefficients by default, not synthetic numbers. The explicit URL parameter mode=demo preserves the old isolated demonstration. The historical panel never calls the Lucky Jet dashboard or demo generator and does not show future signals, stakes or balance. Its API returns only whitelisted observation fields and marks stale/unavailable data; it checks the exporter timestamp. The prior operator-import mode remains a separate configuration.

Deployment: first confirm permission to redistribute the source's historical observations. The API is public; no account or operator round identifiers are exposed. Give the web-service user luckyjet narrowly scoped access via POSIX ACL on /var/lib/aviator-history and latest.json (including a default ACL for the atomic replacement). Check readability as luckyjet after two exporter cycles. Deploy through the existing web update and public site installer; do not restart jet-browser. If a source is unauthorized or not verified, do not redistribute it; leave the API unavailable. A recent timestamp is not verification of completeness or authenticity.

See docs/aviator-local-export.md. No predictions are derived from these values.
