"""Read-only audit of actual published canonical sitemap pages."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import requests
from bs4 import BeautifulSoup

ORIGIN = 'https://jus3d.com'

def inspect(url, html, headers):
    soup = BeautifulSoup(html, 'html.parser')
    issues = []
    head = soup.head
    if head is None:
        return ['Missing document head']
    if not head.title or not head.title.get_text(strip=True):
        issues.append('Missing title')
    descriptions = head.select('meta[name="description"]')
    if len(descriptions) != 1 or not descriptions[0].get('content','').strip():
        issues.append('Missing or duplicate description')
    if [x.get('href') for x in head.select('link[rel="canonical"]')] != [url]:
        issues.append('Canonical mismatch')
    robots = [x.get('content','') for x in head.select('meta[name="robots"], meta[name="googlebot"]')]
    robots.append(headers.get('X-Robots-Tag',''))
    import re
    if any(re.search(r'\b(noindex|none)\b', x, re.I) for x in robots):
        issues.append('Indexing blocked')
    blocks = head.select('script[type="application/ld+json"]')
    if not blocks:
        issues.append('Missing structured data')
    for block in blocks:
        try:
            value = json.loads(block.get_text())
            if not isinstance(value,(dict,list)):
                raise ValueError('Not an object or array')
        except ValueError:
            issues.append('Invalid JSON-LD')
    return issues

def check(url):
    try:
        response = requests.get(url,timeout=25,allow_redirects=False)
        issues = [] if response.status_code == 200 else ['HTTP '+str(response.status_code)]
        if not issues:
            issues.extend(inspect(url,response.text,response.headers))
        return {'url':url,'status':response.status_code,'issues':issues}
    except requests.RequestException as exc:
        return {'url':url,'issues':[str(exc)]}

def main(output):
    response = requests.get(ORIGIN+'/sitemap.xml',timeout=25,allow_redirects=False)
    if response.status_code != 200:
        raise RuntimeError('Sitemap HTTP '+str(response.status_code))
    urls = [e.text or '' for e in ET.fromstring(response.content).findall('.//{*}loc')]
    if not urls or len(urls)!=len(set(urls)):
        raise ValueError('Empty sitemap or duplicate URLs')
    for url in urls:
        p = urlsplit(url)
        if p.scheme!='https' or p.netloc!='jus3d.com' or p.query or p.fragment:
            raise ValueError('Unexpected sitemap URL: '+url)
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = list(pool.map(check,urls))
    report = {'pages_audited':len(pages),'pages_with_issues':sum(bool(p['issues']) for p in pages),'pages':pages}
    Path(output).write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    if report['pages_with_issues']:
        raise SystemExit('Live sitemap audit found issues')

if __name__ == '__main__':
    main(sys.argv[1])
