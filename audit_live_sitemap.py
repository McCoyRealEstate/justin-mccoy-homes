"""Read-only audit of actual published canonical sitemap pages."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from io import BytesIO
import hashlib
from PIL import Image
from install_headshot_favicon import SOURCE, icon_version, check_icons
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import requests
from bs4 import BeautifulSoup
from sitewide_seo import validate_authority, validate_visible_content

ORIGIN = 'https://jus3d.com'

def inspect(url, html, headers, version, require_authority=False, sitemap_routes=None):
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
    if not check_icons(html,version):
        issues.append('Missing or conflicting headshot favicon')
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
    if require_authority:
        try:
            validate_authority(head,urlsplit(url).path)
        except (AssertionError, ValueError, TypeError, AttributeError) as exc:
            issues.append('Professional entity validation failed: '+str(exc))
    if sitemap_routes is not None:
        try:
            validate_visible_content(head,soup,urlsplit(url).path,sitemap_routes)
        except (AssertionError, ValueError, TypeError, AttributeError, KeyError) as exc:
            issues.append('Visible content graph validation failed: '+str(exc))
    return issues

def check(url,version,sitemap_routes=None):
    try:
        response = requests.get(url,timeout=25,allow_redirects=False)
        issues = [] if response.status_code == 200 else ['HTTP '+str(response.status_code)]
        if not issues:
            issues.extend(inspect(url,response.text,response.headers,version,require_authority=True,sitemap_routes=sitemap_routes))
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
    # Use the actual published portrait, not a potentially newer checkout.
    def fetch(path):
        r=requests.get(ORIGIN+'/'+path,timeout=25,allow_redirects=False)
        if r.status_code!=200:
            raise RuntimeError(path+' HTTP '+str(r.status_code))
        if 'noindex' in r.headers.get('X-Robots-Tag','').lower():
            raise RuntimeError('Asset indexing blocked: '+path)
        return r
    source=fetch(SOURCE).content
    version=icon_version(source)
    png=fetch('favicon.png?v='+version)
    touch=fetch('apple-touch-icon.png?v='+version)
    ico=fetch('favicon.ico')
    assert png.headers.get('Content-Type','').split(';')[0].lower()=='image/png', 'Favicon PNG MIME type'
    assert touch.headers.get('Content-Type','').split(';')[0].lower()=='image/png', 'Touch icon MIME type'
    # Exact production manifest hashes avoid image-encoder version differences
    # between the publication runner and the read-only audit runner.
    manifest=json.loads(fetch('data/build-version.json').content)
    for path,content in [(SOURCE,source),('favicon.png',png.content),('apple-touch-icon.png',touch.content),('favicon.ico',ico.content)]:
        assert manifest['files'].get(path)==hashlib.sha256(content).hexdigest(), ('Published asset hash mismatch',path)
    with Image.open(BytesIO(png.content)) as image:
        assert image.format=='PNG' and image.size==(192,192), 'Favicon dimensions'
        image.verify()
    with Image.open(BytesIO(touch.content)) as image:
        assert image.format=='PNG' and image.size==(180,180), 'Touch icon dimensions'
        image.verify()
    with Image.open(BytesIO(ico.content)) as image:
        assert image.format=='ICO' and image.ico.sizes()=={(16,16),(32,32),(48,48)}, 'ICO dimensions'
    routes = frozenset(urlsplit(url).path for url in urls)
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = list(pool.map(lambda url: check(url,version,routes),urls))
    report = {'headshot_favicon_assets_verified':True,'favicon_version':version,'pages_audited':len(pages),'pages_with_issues':sum(bool(p['issues']) for p in pages),'pages':pages}
    Path(output).write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    if report['pages_with_issues']:
        raise SystemExit('Live sitemap audit found issues')

if __name__ == '__main__':
    main(sys.argv[1])
