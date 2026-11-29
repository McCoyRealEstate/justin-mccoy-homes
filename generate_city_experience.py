"""Reuse the deployed homepage UI for existing city SEO routes."""
import re,sys,json
from pathlib import Path
from html import escape
p=Path(sys.argv[1])
base=(p/'index.html').read_text()
cities={'groveland':'Groveland','clermont':'Clermont','minneola':'Minneola','st-cloud':'St. Cloud','davenport':'Davenport','haines-city':'Haines City','kissimmee':'Kissimmee','eustis':'Eustis'}
snapshot=Path(sys.argv[2]) if len(sys.argv)>2 else p/'data/inventory.json'
feed=json.loads(snapshot.read_text())
from xml.etree import ElementTree as ET
def city_slug(value):
    k=re.sub(r'[^a-z0-9]+','-',str(value).lower()).strip('-')
    return 'st-cloud' if k in ('saint-cloud','st-cloud') else k
# Preserve established URLs and add grounded cities from the verified directory.
for community in feed['communities']:
    city=str(community.get('city','')).strip()
    slug=city_slug(city)
    if slug and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug):
        cities.setdefault(slug,city)
# Update the existing Search by City navigation without changing its layout.
nav_pattern=r'(<nav aria-label="New homes by city" class="city-links">).*?(</nav>)'
city_nav=''.join('<a href="/areas/'+slug+'.html">'+escape(city)+' →</a>' for slug,city in cities.items() if (p/'areas'/f'{slug}.html').exists() or any(city_slug(x.get('city',''))==slug for x in feed['communities']))
base,n=re.subn(nav_pattern,lambda m:m[1]+city_nav+'<a href="/communities/">All communities →</a>'+m[2],base,count=1,flags=re.S)
assert n==1,'Missing homepage city navigation'
(p/'index.html').write_text(base)
for slug,city in cities.items():
    file=p/'areas'/f'{slug}.html'
    if file.exists():
        old=file.read_text()
    else:
        if not any(city_slug(x.get('city',''))==slug for x in feed['communities']): continue
        file.parent.mkdir(parents=True,exist_ok=True)
        url='https://jus3d.com/areas/'+slug+'.html'
        title='Lennar New Homes in '+city+', FL | Justin McCoy'
        desc='Explore Lennar new construction homes and communities in '+city+', Florida. Browse available homes and connect with Justin McCoy, New Home Consultant.'
        old='<title>'+escape(title)+'</title><meta name="description" content="'+escape(desc)+'"><link rel="canonical" href="'+url+'"><meta property="og:title" content="'+escape(title)+'"><meta property="og:description" content="'+escape(desc)+'"><meta property="og:url" content="'+url+'">'
    s=base
    # Preserve the existing city-specific search metadata.
    for pattern in [r'<title>.*?</title>',r'<meta name="description"[^>]*>',r'<link rel="canonical"[^>]*>',r'<meta property="og:title"[^>]*>',r'<meta property="og:description"[^>]*>',r'<meta property="og:url"[^>]*>',r'<script type="application/ld\+json">.*?</script>']:
        m=re.search(pattern,old,re.S)
        if m:s=re.sub(pattern,lambda _:m.group(),s,count=1,flags=re.S)
    # Rebuild route-specific identity from the city metadata, including older generated pages.
    from html import unescape
    title=unescape(re.search(r'<title>(.*?)</title>',s,re.S).group(1))
    desc=unescape(re.search(r'<meta name="description" content="([^"]*)"',s).group(1))
    url='https://jus3d.com/areas/'+slug+'.html'
    schema={"@context":"https://schema.org","@type":"WebPage","@id":url+"#webpage","name":title,"description":desc,"url":url,"isPartOf":{"@type":"WebSite","@id":"https://jus3d.com/#website","url":"https://jus3d.com/"},"publisher":{"@type":"Person","@id":"https://jus3d.com/#justin-mccoy","name":"Justin McCoy","jobTitle":"New Home Consultant","url":"https://jus3d.com/","worksFor":{"@type":"Organization","name":"Lennar","url":"https://www.lennar.com/"}}}
    s=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda _: '<script type="application/ld+json">'+json.dumps(schema)+'</script>',s,count=1,flags=re.S)
    s=s.replace('<h1>Find a home <em>you’ll love.</em></h1>','<h1>'+escape(city)+', Florida</h1>')
    s=s.replace('New construction homes across Central Florida.','New construction homes in '+escape(city)+', Florida.')
    s=s.replace('homes=data;verified=meta.verified;', 'const scope='+json.dumps(city)+';data=data.filter(h=>normalizeCity(h.city)===normalizeCity(scope));meta={...meta,directory:(meta.directory||[]).filter(c=>normalizeCity(c.city)===normalizeCity(scope))};homes=data;verified=meta.verified;')
    s=s.replace('const cities=[...new Set([...homes,...(meta.directory||[])].map(h=>h.city).filter(Boolean))].sort();','const cities=[scope];')
    s=s.replace('sel.value=selected;}','sel.value=scope;sel.disabled=true;}',1)
    s=s.replace('</head>','<style>.city-back{display:inline-block;color:#d4b477;margin-bottom:12px;font-size:14px}.hero h1{font-size:clamp(36px,7vw,72px)}</style></head>')
    s=s.replace('<div class="wrap hero-in">','<div class="wrap hero-in"><a class="city-back" href="/">← All Central Florida homes</a>',1)
    assert 'const scope='+json.dumps(city) in s and 'sel.disabled=true' in s and 'https://jus3d.com/areas/'+slug+'.html' in s
    # Restore crawlable community relationships after cloning the homepage.
    from html.parser import HTMLParser
    class HeadingParser(HTMLParser):
        def __init__(self):
            super().__init__(); self.inside=False; self.parts=[]; self.done=False
        def handle_starttag(self, tag, attrs):
            if tag=='h1' and not self.done: self.inside=True
        def handle_endtag(self, tag):
            if tag=='h1' and self.inside: self.inside=False; self.done=True
        def handle_data(self, data):
            if self.inside: self.parts.append(data)
    # Production passes the same normalized snapshot used by the community generator.
    snapshot=Path(sys.argv[2]) if len(sys.argv)>2 else p/'data/inventory.json'
    feed=json.loads(snapshot.read_text())
    def city_key(value):
        key=re.sub(r'[^a-z0-9]','',str(value).lower())
        return 'stcloud' if key=='saintcloud' else key
    directory=[c for c in feed['communities'] if city_key(c['city'])==city_key(city)]
    links=[]
    for c in directory:
        ident=str(c.get('id',''))
        if not re.fullmatch(r'[a-zA-Z0-9_-]+',ident): continue
        if not (p/'communities'/f'{ident}.html').is_file():
            if len(sys.argv)>2: raise AssertionError('Missing community page: '+ident)
            continue
        # Read the verified generated page title rather than assume feed name keys.
        detail=HeadingParser()
        detail.feed((p/'communities'/f'{ident}.html').read_text())
        name=' '.join(' '.join(detail.parts).split())
        if not name: continue
        links.append((ident,name))
    if links:
        schema['mentions']=[{'@type':'WebPage','name':name,'url':'https://jus3d.com/communities/'+ident+'.html'} for ident,name in links]
        s=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda _: '<script type="application/ld+json">'+json.dumps(schema)+'</script>',s,count=1,flags=re.S)
        # Use the existing footer area and native link styling; no new hero or controls.
        section='<section class="section local-search" id="city-community-seo" aria-label="Lennar communities in '+escape(city)+'"><div class="wrap"><h2>Communities in '+escape(city)+'</h2><nav class="city-links" aria-label="Community guides">'+''.join('<a href="/communities/'+ident+'.html">'+escape(name)+' →</a>' for ident,name in links)+'</nav></div></section>'
        marker='<footer class="footer">'
        assert s.count(marker)==1, 'Missing or ambiguous city footer insertion point'
        s=s.replace(marker,section+marker,1)
        assert s.count('id="city-community-seo"')==1, 'City link section not inserted'
        assert all('/communities/'+ident+'.html' in s for ident,_ in links)
        print('Crawlable city community links:',city,len(links))
    file.write_text(s)
    print('Premium city experience:',city)

# Final sitemap includes every generated city route, preserving existing URLs.
sitemap=p/'sitemap.xml'
if sitemap.exists():
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    ET.register_namespace('',ns[1:-1])
    tree=ET.parse(sitemap)
    root=tree.getroot()
    existing={e.text for e in root.findall(ns+'url/'+ns+'loc')}
    for slug in sorted(cities):
        url='https://jus3d.com/areas/'+slug+'.html'
        if (p/'areas'/f'{slug}.html').is_file() and url not in existing:
            ET.SubElement(ET.SubElement(root,ns+'url'),ns+'loc').text=url
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
