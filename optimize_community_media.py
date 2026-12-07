"""Externalize embedded community photos without changing their verified bytes.
Run on assembled public pages, never on the authoritative inventory snapshot.
"""
import base64
import hashlib
from pathlib import Path
import sys
from html import escape
from html.parser import HTMLParser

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

class MediaTags(HTMLParser):
    """Collect exact source ranges; never reserialize unrelated HTML."""
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.offsets=[0]
        for line in html.splitlines(keepends=True):
            self.offsets.append(self.offsets[-1]+len(line))
        self.tags=[]
        self.head_end=None
        self.in_head=False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        line,col=self.getpos()
        start=self.offsets[line-1]+col
        raw=self.get_starttag_text()
        end=start+len(raw)
        if tag=='head':
            self.head_end=end
            self.in_head=True
        if tag=='img' or (tag=='link' and self.in_head):
            self.tags.append((tag,dict(attrs),start,end,raw))

    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)

    def handle_endtag(self,tag):
        if tag=='head':self.in_head=False

def img_markup(attrs,raw):
    # Python dict preserves the original attribute order. Preserve self-closing style.
    return '<img'+''.join(' '+key if value is None else ' '+key+'="'+escape(value,quote=True)+'"' for key,value in attrs.items())+(' />' if raw.endswith('/>') else '>')

def optimize(root):
    root=Path(root)
    results=[]
    for page in sorted((root/'communities').glob('*.html')):
        if page.name=='index.html':continue
        original=page.read_text(encoding='utf-8')
        parser=MediaTags(original)
        if parser.head_end is None:continue
        changes=[]
        count=0
        hero_src=None
        for tag,attrs,start,end,raw in parser.tags:
            if tag!='img':continue
            old=attrs.copy()
            src=attrs.get('src')
            url=externalize(root,src)
            if url!=src:
                attrs['src']=url
                count+=1
            classes=(attrs.get('class') or '').split()
            if hero_src is None and any(c in classes for c in ('community-hero-image','retired-monument')) and isinstance(url,str) and url.startswith('/assets/inventory/'):
                assert (root/url.lstrip('/')).is_file(),url
                hero_src=url
                attrs.update(loading='eager',fetchpriority='high')
            if attrs!=old:changes.append((start,end,img_markup(attrs,raw)))
        if hero_src:
            matches=[(start,end) for tag,attrs,start,end,raw in parser.tags if tag=='link' and 'preload' in (attrs.get('rel') or '').split() and attrs.get('as')=='image' and attrs.get('href')==hero_src]
            for start,end in matches[1:]:changes.append((start,end,''))
            if not matches:
                at=parser.head_end
                changes.append((at,at,'<link rel="preload" as="image" href="'+escape(hero_src,quote=True)+'" fetchpriority="high">'))
        if changes:
            updated=original
            for start,end,replacement in sorted(changes,reverse=True):
                updated=updated[:start]+replacement+updated[end:]
            page.write_text(updated,encoding='utf-8')
            results.append((page.name,count,len(original.encode()),len(updated.encode())))
    return results

if __name__=='__main__':
    for page,count,before,after in optimize(sys.argv[1]):
        print(f'Community media: {page} {count} photos; HTML {before} -> {after} bytes')
