"""Attach shared analytics to customer-facing production routes only."""
from pathlib import Path
import hashlib
import re
import sys

def install(root):
    root = Path(root)
    asset = root / 'assets/jm-analytics.js'
    version = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
    tag = f'<script defer src="/assets/jm-analytics.js?v={version}"></script>'
    pages = [root / 'index.html']
    for folder in ('areas','communities','homes','appointments','compare','collections','realtors','home-finder','about'):
        pages.extend((root / folder).rglob('*.html'))
    count = 0
    for page in pages:
        html = page.read_text(encoding='utf-8')
        if re.search(r'<meta[^>]+http-equiv=["\']refresh', html, re.I):
            continue
        html = re.sub(r'<script\b[^>]*src=["\']/assets/jm-analytics\.js(?:\?[^"\']*)?["\'][^>]*>\s*</script>', '', html, flags=re.I)
        html, n = re.subn(r'</head\s*>', lambda m: tag + m.group(), html, count=1, flags=re.I)
        if n != 1:
            raise ValueError(f'Missing head: {page}')
        page.write_text(html, encoding='utf-8')
        count += 1
    return count

if __name__ == '__main__':
    print('Analytics-enabled pages:', install(sys.argv[1]))
