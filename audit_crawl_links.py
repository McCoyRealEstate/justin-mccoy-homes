"""Validate crawlable links in the assembled production site."""
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
import sys
from collections import deque

ORIGIN = 'https://jus3d.com'

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href') and 'nofollow' not in (a.get('rel') or '').lower().split():
            self.hrefs.append(a['href'])

def audit(root, *, include_metrics=False):
    root = Path(root)
    urls = {e.text for e in ET.parse(root/'sitemap.xml').findall('.//{*}loc')}
    assert ORIGIN+'/' in urls
    graph = {}
    for url in urls:
        p = urlsplit(url)
        assert p.scheme == 'https' and p.netloc == 'jus3d.com' and not p.query and not p.fragment
        rel = p.path.lstrip('/')
        file = root/(rel+'index.html' if not rel or rel.endswith('/') else rel)
        assert file.resolve().is_relative_to(root.resolve()), url
        parser = Links()
        parser.feed(file.read_text(encoding='utf-8'))
        targets = set()
        for href in parser.hrefs:
            t = urlsplit(urljoin(url, href))
            target = urlunsplit((t.scheme,t.netloc,t.path,'',''))
            if target in urls:
                targets.add(target)
        graph[url] = targets
    # Shortest static-link distance from the homepage. Count distinct linking
    # pages, not repeated navigation links or links to the page itself.
    depths = {ORIGIN+'/': 0}
    pending = deque([ORIGIN+'/'])
    while pending:
        url = pending.popleft()
        for target in sorted(graph[url]):
            if target not in depths:
                depths[target] = depths[url]+1
                pending.append(target)
    seen = set(depths)
    missing = sorted(urls-seen)
    print(f'Crawlable sitemap pages: {len(seen)}/{len(urls)}')
    if missing:
        raise ValueError('Unreachable sitemap pages: '+', '.join(missing))
    if include_metrics:
        inbound = {url: set() for url in urls}
        for source, targets in graph.items():
            for target in targets-{source}:
                inbound[target].add(source)
        return {url: {'click_depth': depths[url],
                      'inbound_linking_pages': len(inbound[url]),
                      'outbound_sitemap_pages': len(graph[url]-{url})}
                for url in sorted(urls)}
    return seen

if __name__ == '__main__':
    audit(sys.argv[1])
