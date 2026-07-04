# Public Repository Safety Checklist

Before pushing this project to GitHub, make sure these are excluded:

- `browser_profile_chromium/`
- `headers_local.json`
- cookies, tokens, local request headers, session values
- raw job-detail JSON dumps
- full scraped job descriptions
- raw datasets with employer emails or phone numbers
- cache folders, logs, browser storage, temporary checkpoints
- large CSV files generated from scraping runs

This portfolio package includes schemas and aggregate outputs instead of raw scraped content.

## Recommended GitHub visibility

Use a public repo only for the sanitized version. Keep the full scrape outputs and local browser/session files in a private folder outside the Git repository.
