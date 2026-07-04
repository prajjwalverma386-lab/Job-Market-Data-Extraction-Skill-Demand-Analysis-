from pathlib import Path

blocked = [
    'browser_profile_chromium', 'headers_local.json', 'Cookies',
    'job_details_api_json', 'Session Storage', 'Local Storage'
]
root = Path('.')
problems = []
for p in root.rglob('*'):
    s = str(p)
    if any(b.lower() in s.lower() for b in blocked):
        problems.append(s)

if problems:
    print('Potential private files found:')
    for p in problems[:100]:
        print(' -', p)
    raise SystemExit(1)
print('No obvious private scrape/session files found.')
