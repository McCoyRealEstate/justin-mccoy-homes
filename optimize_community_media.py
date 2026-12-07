"""Externalize embedded community photos without changing their verified bytes.
Run on assembled public pages, never on the authoritative inventory snapshot.
"""
import base64
import hashlib
from pathlib import Path
import sys
from bs4 import BeautifulSoup

TYPES={'image/jpeg':'jpg','image/png':'png','image/webp':'webp','image/gif':'gif'}

def externalize(root, source):
    if not isinstance(source,str) or not source.startswith('data:image/'):
        return source
    header,sep,encoded=source.partition(',')
    mime=header.removeprefix('data:').removesuffix(';base64')
    if not sep or not header.endswith(';base64') or mime not in TYPES:
        return source
    try:
        raw=base64.b64decode(encoded,validate=True)
    except ValueError:
        return source
    if not raw:return source
    name=hashlib.sha256(raw).hexdigest()+'.'+TYPES[mime]
    target=root/'assets'/'inventory'/name
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():target.write_bytes(raw)
    if target.read_bytes()!=raw:raise ValueError('Content-addressed asset mismatch: '+name)
    return '/assets/inventory/'+name

def optimize(root):
    root=Path(root)
    results=[]
    for page in sorted((root/'communities').glob('*.html')):
        if page.name=='index.html':continue
        original=page.read_text(encoding='utf-8')
        doc=BeautifulSoup(original,'html.parser')
        if not doc.head:continue
        changed=0
        for img in doc.find_all('img',src=True):
            src=img['src']
            url=externalize(root,src)
            if url!=src:
                img['src']=url
                changed+=1
        hero_changed=False
        hero=doc.select_one('img.community-hero-image, img.retired-monument')
        if hero and hero.get('src','').startswith('/assets/inventory/'):
            src=hero['src']
            assert (root/src.lstrip('/')).is_file(),src
            for key,value in (('loading','eager'),('fetchpriority','high')):
                if hero.get(key)!=value:
                    hero[key]=value
                    hero_changed=True
            matches=[link for link in doc.head.select('link[rel="preload"][as="image"]') if link.get('href')==src]
            for duplicate in matches[1:]:
                duplicate.decompose()
                hero_changed=True
            if not matches:
                # Start fetching the same verified hero before the body is parsed.
                preload=doc.new_tag('link',attrs={'rel':'preload','as':'image','href':src,'fetchpriority':'high'})
                doc.head.insert(0,preload)
                hero_changed=True
        if changed or hero_changed:
            updated=str(doc)
            page.write_text(updated,encoding='utf-8')
            results.append((page.name,changed,len(original.encode()),len(updated.encode())))
    return results

if __name__=='__main__':
    for page,count,before,after in optimize(sys.argv[1]):
        print(f'Community media: {page} {count} photos; HTML {before} -> {after} bytes')
