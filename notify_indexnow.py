"""Notify IndexNow only after verified, meaningful public page changes."""
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import requests
from bs4 import BeautifulSoup

ORIGIN = 'https://jus3d.com'
KEY = 'bf802aa818d446d6a0c2777cb97d0b52'
KEY_URL = ORIGIN + '/' + KEY + '.txt'
ENDPOINT = 'https://api.indexnow.org/indexnow'
STATE_NAME = 'indexnow-state-v1'
# Exact deployment used for the completed initial 44-URL submission.
INITIAL_ARTIFACT = 15977937507
INITIAL_COMMIT = '6aa8a6f4dc127f414089ecd127d7551143070f4c'

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def route(url):
    p = urlsplit(url)
    if (p.scheme != 'https' or p.netloc != 'jus3d.com' or p.query or p.fragment
            or not re.fullmatch(r'/(?:[a-z0-9_-]+/)*(?:[a-z0-9_-]+\.html)?',p.path)):
        raise ValueError('Unexpected public URL: '+url)
    return p.path

def urls_from(xml):
    urls = [e.text or '' for e in ET.fromstring(xml).findall('.//{*}loc')]
    if not urls or len(urls)!=len(set(urls)) or ORIGIN+'/' not in urls:
        raise ValueError('Incomplete or duplicate sitemap')
    for url in urls:
        route(url)
    return sorted(urls)

def page_fingerprint(url, html, feed):
    soup = BeautifulSoup(html,'html.parser')
    if not soup.head or not soup.body or not soup.title:
        raise ValueError('Incomplete page: '+url)
    if [x.get('href') for x in soup.head.select('link[rel="canonical"]')] != [url]:
        raise ValueError('Canonical mismatch: '+url)
    if any(re.search(r'\b(noindex|none)\b',x.get('content',''),re.I)
           for x in soup.head.select('meta[name="robots"],meta[name="googlebot"]')):
        raise ValueError('Indexability mismatch: '+url)
    description = soup.head.select('meta[name="description"]')
    if len(description)!=1 or not description[0].get('content','').strip():
        raise ValueError('Invalid description: '+url)
    schema = [json.loads(x.get_text()) for x in soup.head.select('script[type="application/ld+json"]')]
    if not schema:
        raise ValueError('Missing structured data: '+url)
    # Do not notify for a mere timestamp refresh, stylesheet, or tracking code.
    for node in soup.body.select('script,style,noscript,#inventory-checked,[data-inventory-freshness]'):
        node.decompose()
    body = soup.body
    content = {'title':soup.title.get_text(strip=True),'description':description[0]['content'],
               'schema':schema,'text':' '.join(body.stripped_strings),
               'links':[(a.get('href',''),' '.join(a.stripped_strings)) for a in body.select('a[href]')],
               'images':[(x.get('src',''),x.get('alt','')) for x in body.select('img')]}
    # The home search uses a separate verified feed, not static inventory HTML.
    if route(url) in ('/','/communities/','/areas/'):
        homes=feed['D']['h']; communities=feed['D']['c']
        if not homes or not communities:
            raise ValueError('Incomplete verified feed')
        if route(url)=='/':
            # Feed photo references are part of the visible property details.
            content['photos'] = {k:feed.get(k) for k in ('IMG','PH','PLANPH','HIMG','LU')}
            content['inventory'] = sorted(homes,key=lambda h:str(h['lot']))
            content['directory'] = sorted(communities,key=lambda c:str(c['id']))
        else:
            counts={}
            for h in homes:
                row=counts.setdefault(h['cm'],{'count':0,'prices':[]})
                row['count']+=1
                if h.get('p') and h.get('np')!=1:
                    row['prices'].append(h['p'])
            content['directory'] = sorted(communities,key=lambda c:str(c['id']))
            content['availability']={k:[v['count'],min(v['prices']) if v['prices'] else None] for k,v in counts.items()}
    held=feed.get('_held_lots',[])
    if route(url)=='/':
        content['held_lots']=held
        content['verification_status']=feed.get('_verification_status')
    elif held:
        content['held_lots']=[lot for lot in held if lot in str(body).lower()]
    return digest(content)

def snapshot(read, workers=4):
    manifest=json.loads(read('/data/build-version.json'))
    urls=urls_from(read('/sitemap.xml'))
    feed_bytes=read('/data/verified-homepage.json')
    if manifest['files'].get('data/verified-homepage.json')!=hashlib.sha256(feed_bytes).hexdigest():
        raise ValueError('Feed does not match published build')
    feed=json.loads(feed_bytes)
    freshness=json.loads(read('/data/inventory-freshness.json'))
    feed['_held_lots']=sorted(str(h['lot']).lower() for h in freshness.get('held_removals',[]))
    feed['_verification_status']=freshness.get('verification_status')
    def one(url):
        path=route(url)
        raw=read(path)
        if path=='/' and manifest['files'].get('index.html')!=hashlib.sha256(raw).hexdigest():
            raise ValueError('Homepage does not match published build')
        return url,page_fingerprint(url,raw,feed)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pages=dict(pool.map(one,urls))
    if json.loads(read('/data/build-version.json'))!=manifest:
        raise ValueError('Published build changed during inspection; retry later')
    return {'version':1,'commit':manifest['commit'],'pages':pages}

def changed(old,new):
    if old.get('version')!=1 or new.get('version')!=1 or not old.get('pages') or not new.get('pages'):
        raise ValueError('Missing or incompatible state')
    before,after=old['pages'],new['pages']
    for url in set(before)|set(after):
        route(url)
    return sorted(url for url in set(before)|set(after) if before.get(url)!=after.get(url))

def fetch_live(path):
    r=requests.get(ORIGIN+path,headers={'Cache-Control':'no-cache'},timeout=25,allow_redirects=False)
    if r.status_code!=200:
        raise RuntimeError('Live fetch failed: '+path+' HTTP '+str(r.status_code))
    if re.search(r'\b(noindex|none)\b',r.headers.get('X-Robots-Tag',''),re.I) and (path.endswith('.html') or path.endswith('/')):
        raise ValueError('Unexpected indexing header: '+path)
    return r.content

def removed_verified(url):
    r=requests.get(url,timeout=25,allow_redirects=False,headers={'Cache-Control':'no-cache'})
    if r.status_code in (404,410):
        return
    if r.status_code in (301,302,307,308) and r.headers.get('Location'):
        return
    if r.status_code==200:
        soup=BeautifulSoup(r.content,'html.parser')
        robots=[r.headers.get('X-Robots-Tag','')]+[x.get('content','') for x in soup.select('head meta[name="robots"],head meta[name="googlebot"]')]
        canon=[x.get('href') for x in soup.select('head link[rel="canonical"]')]
        if any(re.search(r'\b(noindex|none)\b',v,re.I) for v in robots) or (len(canon)==1 and canon[0] and canon[0]!=url):
            return
    raise ValueError('Sitemap removal not confirmed on live URL: '+url)

def github_get(path):
    api='https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY']+'/actions/'
    r=requests.get(api+path,headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],
                                    'Accept':'application/vnd.github+json'},timeout=90)
    r.raise_for_status()
    return r

def archive(artifact_id):
    return zipfile.ZipFile(io.BytesIO(github_get('artifacts/'+str(artifact_id)+'/zip').content))

def prior_state():
    artifacts=github_get('artifacts?name='+STATE_NAME+'&per_page=100').json()['artifacts']
    valid=sorted((a for a in artifacts if a['name']==STATE_NAME and not a['expired']),key=lambda a:a['created_at'],reverse=True)
    if valid:
        with archive(valid[0]['id']) as z:
            return json.loads(z.read('indexnow-state.json'))
    # Bootstrap from the actual initial submission build, not an arbitrary
    # current snapshot. If the artifact expired, fail visibly rather than spam.
    with archive(INITIAL_ARTIFACT) as z:
        names=[n for n in z.namelist() if n.endswith('.tar') or n.endswith('.tar.gz')]
        if len(names)!=1:
            raise ValueError('Unexpected initial Pages artifact')
        with tarfile.open(fileobj=io.BytesIO(z.read(names[0])),mode='r:*') as tar:
            members={m.name.removeprefix('./'):m for m in tar.getmembers() if m.isfile()}
            def read(path):
                rel=path.lstrip('/')
                if not rel or rel.endswith('/'):
                    rel+='index.html'
                return tar.extractfile(members[rel]).read()
            old=snapshot(read,workers=1)
    if old['commit']!=INITIAL_COMMIT:
        raise ValueError('Unexpected initial deployment identity')
    return old

def main(output):
    if fetch_live('/'+KEY+'.txt').decode().strip()!=KEY:
        raise ValueError('Live IndexNow verification key mismatch')
    old=prior_state()
    new=snapshot(fetch_live)
    delta=changed(old,new)
    for url in set(old['pages'])-set(new['pages']):
        removed_verified(url)
    # A second identity check prevents sending obsolete changes after a newer
    # deployment begins while the snapshot is being read.
    if json.loads(fetch_live('/data/build-version.json'))['commit']!=new['commit']:
        raise ValueError('New deployment detected; retry on next run')
    if delta:
        response=requests.post(ENDPOINT,json={'host':'jus3d.com','key':KEY,'keyLocation':KEY_URL,'urlList':delta},timeout=30,allow_redirects=False)
        print('IndexNow HTTP',response.status_code,'URLs:',json.dumps(delta))
        if response.status_code not in (200,202):
            raise RuntimeError('IndexNow rejected notification; retain prior state')
    else:
        print('No meaningful public URL changes; no submission')
    Path(output).write_text(json.dumps(new,sort_keys=True,indent=2),encoding='utf-8')

if __name__=='__main__':
    main(sys.argv[1])
