"""Reuse the deployed homepage UI for existing city SEO routes."""
import re,sys,json
from pathlib import Path
from html import escape
from city_directory import city_routes, city_slug
from directory_media import directory_photo
from community_lifecycle import ACTIVE_AVAILABILITY
from seo_copy import city_description, community_buyer_context, community_guide_actions, city_search_title, regional_city_guide
from nextgen_cards import install_script
p=Path(sys.argv[1])
base=install_script((p/'index.html').read_text())
collection_page=p/'collections'/'index.html'
if collection_page.is_file():
    collection_page.write_text(install_script(collection_page.read_text()),encoding='utf-8')
snapshot=Path(sys.argv[2]) if len(sys.argv)>2 else p/'data/inventory.json'
feed=json.loads(snapshot.read_text())
from xml.etree import ElementTree as ET
cities=city_routes(feed['communities'])
# Generate a private-by-default, inventory-backed buyer matching tool.
if (Path(__file__).resolve().parent/'home-finder-body.html').exists():
    finder=p/'home-finder'
    finder.mkdir(exist_ok=True)
    fields=('lot','plan','city','community','community_id','price','beds','baths','sqft','availability','address','photo','photo_label')
    (finder/'inventory.json').write_text(json.dumps([{k:h.get(k) for k in fields} for h in feed.get('homes',[])]))
    finder_head=base.split('<body>',1)[0]
    finder_head=re.sub(r'<title>.*?</title>','<title>Intelligent Home Finder | Justin McCoy</title>',finder_head,count=1,flags=re.S)
    finder_head=re.sub(r'<link rel="canonical"[^>]*>','<link rel="canonical" href="https://jus3d.com/home-finder/">',finder_head,count=1)
    finder_head=re.sub(r'<script type="application/ld\+json">.*?</script>','',finder_head,flags=re.S)
    finder_head=re.sub(r'<meta name="description"[^>]*>','<meta name="description" content="Match your preferences to available Lennar Orlando new homes.">',finder_head,count=1)
    finder_head=finder_head.replace('</head>','<meta name="robots" content="noindex,follow"><script defer src="/assets/in-place-property-dialog.js"></script></head>')
    finder_header=re.search(r'<header class="nav">.*?</header>',base,re.S).group()
    finder_header=re.sub(r'href="#([^"]+)"',r'href="/#\1"',finder_header)
    finder_footer=re.search(r'<footer class="footer">.*?</footer>',base,re.S).group()
    finder_body=(Path(__file__).resolve().parent/'home-finder-body.html').read_text()
    (finder/'index.html').write_text(finder_head+'<body>'+finder_header+finder_body+finder_footer+'<script defer src="/assets/jm-language.js"></script><script defer src="/home-finder-engine.js"></script><script defer src="/home-finder.js?v='+__import__('hashlib').sha256((Path(__file__).resolve().parent/'home-finder.js').read_bytes()).hexdigest()[:16]+'"></script></body></html>')
    cta='<div class="hf-entry" style="text-align:center;margin:12px 0 20px"><a href="/home-finder/" style="display:flex;box-sizing:border-box;width:fit-content;max-width:calc(100% - 24px);margin:0 auto;align-items:center;justify-content:center;min-height:44px;gap:8px;padding:4px 5px 4px 12px;background:linear-gradient(180deg,#e2c38c,#cba568);color:#102d49;border:1px solid #b89557;border-radius:999px;box-shadow:0 3px 7px #102d491c,inset 0 1px 0 #f7e4bb;font-size:clamp(12px,3.5vw,14px);line-height:1.2;font-weight:650;text-decoration:none"><span style="display:flex;align-items:center;justify-content:center;gap:5px;min-width:0"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" style="flex-shrink:0;display:block" fill="currentColor"><path d="M10 0 Q10 8 19 9 Q10 10 10 18 Q9 10 1 9 Q9 8 10 0Z"/><path d="M19 11 Q19 16 24 17 Q19 18 19 23 Q18 18 14 17 Q18 16 19 11Z"/><path d="M5 15 Q5 19 10 20 Q5 21 5 24 Q4 21 0 20 Q4 19 5 15Z"/></svg><span style="text-align:center">Intelligent Home Finder</span></span><span aria-hidden="true" style="display:grid;place-items:center;flex-shrink:0;width:30px;height:30px;border-radius:50%;background:#102d49;color:#e2c38c;font-size:19px;line-height:1">→</span></a></div>'
    anchor='<div class="section-head browse-results-heading" id="homes-heading">'
    assert base.count(anchor)==1,'Missing finder placement anchor'
    base=base.replace(anchor,cta+anchor,1)
    (p/'home-finder-engine.js').write_text((Path(__file__).resolve().parent/'home-finder-engine.js').read_text())
    (p/'home-finder.js').write_text((Path(__file__).resolve().parent/'home-finder.js').read_text())
# Update the existing Search by City navigation without changing its layout.
nav_pattern=r'(<nav aria-label="New homes by city" class="city-links">).*?(</nav>)'
city_nav=''.join('<a href="/areas/'+slug+'.html">'+escape(city)+' →</a>' for slug,city in cities.items())
base,n=re.subn(nav_pattern,lambda m:m[1]+city_nav+'<a href="/communities/">All Communities →</a><a href="/areas/">All Cities →</a>'+m[2],base,count=1,flags=re.S)
assert n==1,'Missing homepage city navigation'
(p/'index.html').write_text(base)
# Keep historical SEO routes functional without advertising inactive cities.
for file in sorted((p/'areas').glob('*.html')):
    if file.stem != 'index':
        cities.setdefault(file.stem, 'St. Cloud' if file.stem == 'st-cloud' else file.stem.replace('-', ' ').title())
for slug,city in cities.items():
    file=p/'areas'/f'{slug}.html'
    if file.exists():
        old=file.read_text()
    else:
        if not any(city_slug(x.get('city',''))==slug for x in feed['communities']): continue
        file.parent.mkdir(parents=True,exist_ok=True)
        url='https://jus3d.com/areas/'+slug+'.html'
        title=city_search_title(city)
        desc='Explore Lennar new construction homes and communities in '+city+', Florida. Browse available homes and connect with Justin McCoy, New Home Consultant.'
        old='<title>'+escape(title)+'</title><meta name="description" content="'+escape(desc)+'"><link rel="canonical" href="'+url+'"><meta property="og:title" content="'+escape(title)+'"><meta property="og:description" content="'+escape(desc)+'"><meta property="og:url" content="'+url+'">'
    s=base
    # Preserve the existing city-specific search metadata.
    for pattern in [r'<title>.*?</title>',r'<meta name="description"[^>]*>',r'<link rel="canonical"[^>]*>',r'<meta property="og:title"[^>]*>',r'<meta property="og:description"[^>]*>',r'<meta property="og:url"[^>]*>',r'<script type="application/ld\+json">.*?</script>']:
        m=re.search(pattern,old,re.S)
        if m:s=re.sub(pattern,lambda _:m.group(),s,count=1,flags=re.S)
    # Rebuild route-specific identity from the city metadata, including older generated pages.
    from html import unescape
    title=city_search_title(city)
    s=re.sub(r'<title>.*?</title>',lambda _: '<title>'+escape(title)+'</title>',s,count=1,flags=re.S)
    s=re.sub(r'<meta property="og:title"[^>]*>',lambda _: '<meta property="og:title" content="'+escape(title)+'">',s,count=1)
    # Use current generator copy rather than stale metadata from a previous refresh.
    desc=city_description(slug, city, (h for h in feed['homes'] if city_slug(h.get('city',''))==slug))
    for pattern,value in [(r'<meta name="description"[^>]*>','<meta name="description" content="'+escape(desc)+'">'),(r'<meta property="og:description"[^>]*>','<meta property="og:description" content="'+escape(desc)+'">'),(r'<meta name="twitter:title"[^>]*>','<meta name="twitter:title" content="'+escape(title)+'">'),(r'<meta name="twitter:description"[^>]*>','<meta name="twitter:description" content="'+escape(desc)+'">')]:
        s,n=re.subn(pattern,lambda _:value,s,count=1)
        if not n: s=s.replace('</head>',value+'</head>',1)
    url='https://jus3d.com/areas/'+slug+'.html'
    schema={"@context":"https://schema.org","@type":"WebPage","@id":url+"#webpage","name":title,"description":desc,"url":url,"isPartOf":{"@type":"WebSite","@id":"https://jus3d.com/#website","url":"https://jus3d.com/"},"publisher":{"@type":"Person","@id":"https://jus3d.com/#justin-mccoy","name":"Justin McCoy","jobTitle":"New Home Consultant","url":"https://jus3d.com/","worksFor":{"@type":"Organization","name":"Lennar","url":"https://www.lennar.com/"}}}
    s=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda _: '<script type="application/ld+json">'+json.dumps(schema)+'</script>',s,count=1,flags=re.S)
    s=s.replace('<h1>Find a home <em>you’ll love.</em></h1>','<h1>'+escape(city)+', Florida</h1>')
    s=s.replace('New construction homes across Central Florida.','New construction homes in '+escape(city)+', Florida.')
    s=s.replace('homes=data;verified=meta.verified;', 'const scope='+json.dumps(city)+';data=data.filter(h=>normalizeCity(h.city)===normalizeCity(scope));meta={...meta,directory:(meta.directory||[]).filter(c=>normalizeCity(c.city)===normalizeCity(scope))};homes=data;verified=meta.verified;')
    s=s.replace('const cities=[...new Set([...homes,...(meta.directory||[])].map(h=>h.city).filter(Boolean))].sort();','const cities=[scope];')
    s=s.replace('sel.value=selected;}','sel.value=scope;sel.disabled=true;}',1)
    s=s.replace('</head>','<style>.city-back{display:inline-block;color:#d4b477;margin-bottom:12px;font-size:14px}.hero h1{font-size:clamp(36px,7vw,72px)}</style></head>')
    s=s.replace('<div class="wrap hero-in">','<div class="wrap hero-in"><a class="city-back" href="/">← All Central Florida Homes</a>',1)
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
        s=s.replace('</main>'+marker,section+'</main>'+marker,1) if '</main>'+marker in s else s.replace(marker,section+marker,1)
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

# Both directory hubs use the actual production homepage shell, not a parallel theme.
def directory_hub(kind):
    community_mode=kind=='communities'
    folder=p/kind
    folder.mkdir(exist_ok=True)
    target=folder/'index.html'
    canonical='https://jus3d.com/'+kind+'/'
    heading='Explore Our Communities' if community_mode else 'Explore by City'
    description='Explore Lennar communities across Central Florida, compare community locations and browse new homes with Orlando New Home Consultant Justin McCoy.' if community_mode else 'Browse Lennar new construction homes by Central Florida city, compare local communities and floor plans, and arrange a tour with Justin McCoy.'
    title=('Lennar Communities Near Orlando | Justin McCoy' if community_mode else 'New Homes by City Near Orlando | Justin McCoy')
    head=base.split('<body>',1)[0]
    head=re.sub(r'<title>.*?</title>',lambda _: '<title>'+escape(title)+'</title>',head,count=1,flags=re.S)
    for pattern,value in [(r'<meta name="description"[^>]*>','<meta name="description" content="'+escape(description)+'">'),(r'<link rel="canonical"[^>]*>','<link rel="canonical" href="'+canonical+'">'),(r'<meta property="og:title"[^>]*>','<meta property="og:title" content="'+escape(title)+'">'),(r'<meta property="og:description"[^>]*>','<meta property="og:description" content="'+escape(description)+'">'),(r'<meta property="og:url"[^>]*>','<meta property="og:url" content="'+canonical+'">'),(r'<meta name="twitter:title"[^>]*>','<meta name="twitter:title" content="'+escape(title)+'">'),(r'<meta name="twitter:description"[^>]*>','<meta name="twitter:description" content="'+escape(description)+'">')]:
        head,n=re.subn(pattern,lambda _:value,head,count=1)
        if not n: head=head.replace('</head>',value+'</head>')
    schema={'@context':'https://schema.org','@type':'CollectionPage','name':title,'url':canonical,'description':description,'isPartOf':{'@id':'https://jus3d.com/#website'}}
    head=re.sub(r'<script type="application/ld\+json">.*?</script>',lambda _: '<script type="application/ld+json">'+json.dumps(schema)+'</script>',head,count=1,flags=re.S)
    header=re.search(r'<header class="nav">.*?</header>',base,re.S).group()
    header=re.sub(r'href="#([^"]+)"',r'href="/#\1"',header)
    footer=re.search(r'<footer class="footer">.*?</footer>',base,re.S).group()
    cards=[]
    if community_mode:
        for c in sorted(feed['communities'],key=lambda c:c.get('community','').casefold()):
            ident=str(c.get('id',''))
            if not re.fullmatch(r'[a-zA-Z0-9_-]+',ident) or not (folder/(ident+'.html')).is_file(): continue
            name=escape(c.get('community',ident))
            city=escape(c.get('city',''))
            photo=c.get('monument_photo') or ''
            # All community links remain in the server-rendered directory.
            # Prioritize the first photo (potential LCP); defer the rest.
            if photo.startswith(('https://','data:image/')):
                photo=directory_photo(p,photo)
                loading='loading="eager" fetchpriority="high"' if not cards else 'loading="lazy" decoding="async"'
                art='<div class="community-art photo"><img '+loading+' src="'+escape(photo,quote=True)+'" alt="'+name+' community"></div>'
            else:
                art='<div class="community-art">'+name+'</div>'
            cards.append('<article class="community-item">'+art+'<div class="community-info"><h3><a class="community-name-link" href="/communities/'+ident+'.html">'+name+'</a></h3><p class="loc">'+city+', Florida</p><a href="/communities/'+ident+'.html">Explore Community →</a></div></article>')
    else:
        for slug,city in city_routes(feed['communities']).items():
            cards.append('<a href="/areas/'+slug+'.html">'+escape(city)+', FL →</a>')
    grid='community-grid' if community_mode else 'city-links'
    grid_id=' id="community-results"' if community_mode else ''
    other='/areas/' if community_mode else '/communities/'
    label='Browse by City' if community_mode else 'All Communities'
    hero='<section class="hero"><div class="wrap hero-in"><div class="eyebrow">Lennar Orlando</div><h1>'+heading+'</h1><p>'+description+'</p></div></section>'
    content='<main class="section"><div class="wrap"><div class="section-head"><div><div class="kicker">CENTRAL FLORIDA</div><h2>'+('Communities' if community_mode else 'Cities')+'</h2></div></div><nav'+grid_id+' class="'+grid+'" aria-label="'+heading+'">'+''.join(cards)+'</nav><div class="city-links"><a href="'+other+'">'+label+' →</a><a href="/#homes">Search All Homes →</a></div></div></main>'
    if not community_mode:
        active_cities=city_routes(feed['communities'])
        valid_routes={'/areas/'+slug+'.html' for slug in active_cities if (p/'areas'/f'{slug}.html').is_file()}
        content+=regional_city_guide(active_cities,valid_routes)
    scripts=''.join('<script defer src="/assets/'+name+'"></script>' for name in ('jm-language.js','jm-contact.js') if '/assets/'+name not in head)
    if community_mode:
        head=head.replace('</head>','<style>#community-results .community-info h3>a.community-name-link{display:inline!important;font:inherit!important;color:inherit!important;text-align:inherit!important;background:transparent!important;border:0!important;border-radius:0!important;min-height:0!important;padding:0!important;margin:0!important;text-decoration:none!important}#community-results .community-info h3>a.community-name-link:focus-visible{outline:2px solid #b49352;outline-offset:3px}</style></head>',1)
    target.write_text(head+'<body>'+header+hero+content+footer+scripts+'</body></html>',encoding='utf-8')
    print('Homepage-style directory:',canonical,len(cards))
directory_hub('communities')
directory_hub('areas')

# Reuse the same homepage shell for every no-inventory community landing page.
registry_file=p/'data/community-seo-registry.json'
registry=json.loads(registry_file.read_text()) if registry_file.exists() else {}
known={**registry,**{c['id']:c for c in feed['communities']}}
for file in sorted((p/'communities').glob('*.html')):
    if file.stem=='index':continue
    old=file.read_text()
    if not re.search(r'<h1>Still interested in .*?</h1>',old,re.I|re.S):continue
    c=known.get(file.stem,{})
    heading=re.search(r'<h1>(Still interested in .*?)</h1>',old,re.I|re.S).group(1)
    name=heading[len('Still interested in '):].rstrip('?')
    city=escape(c.get('city',''))
    photo=c.get('monument_photo') or registry.get(file.stem,{}).get('monument_photo','')
    if not photo:
        m=re.search(r'<img class="community-hero-image" src="([^"]+)"',old)
        if m:
            from html import unescape
            photo=unescape(m.group(1))
    head=base.split('<body>',1)[0]
    for pattern in [r'<title>.*?</title>',r'<meta name="description"[^>]*>',r'<link rel="canonical"[^>]*>',r'<meta property="og:title"[^>]*>',r'<meta property="og:description"[^>]*>',r'<meta property="og:url"[^>]*>',r'<script type="application/ld\+json">.*?</script>']:
        m=re.search(pattern,old,re.S)
        if m:head=re.sub(pattern,lambda _:m.group(),head,count=1,flags=re.S)
    header=re.search(r'<header class="nav">.*?</header>',base,re.S).group()
    header=re.sub(r'href="#([^"]+)"',r'href="/#\1"',header)
    footer=re.search(r'<footer class="footer">.*?</footer>',base,re.S).group()
    art='<img class="retired-monument" src="'+escape(photo,quote=True)+'" alt="'+name+' community entrance">' if photo.startswith(('https://','data:image/')) else ''
    cards=[]
    section=re.search(r'<h2>Explore Nearby Communities</h2>(.*?)</section>',old,re.S)
    if section:
        for item in re.finditer(r'<article>.*?<a href="/communities/([^"]+)\.html">(.*?)</a>.*?<p>(.*?)</p>.*?</article>',section.group(1),re.S):
            ident,label,detail=item.groups()
            alternative=known.get(ident,{})
            image=alternative.get('monument_photo') or ''
            city_label=escape(alternative.get('city',''))
            art_card='<div class="community-art photo"><img loading="lazy" decoding="async" src="'+escape(image,quote=True)+'" alt="'+label+' community"></div>' if image.startswith(('https://','data:image/')) else '<div class="community-art">'+city_label+', Florida</div>'
            available=[h for h in feed.get('homes',[]) if h.get('community_id')==ident and h.get('availability') in ACTIVE_AVAILABILITY]
            prices=[h['price'] for h in available if isinstance(h.get('price'),(int,float)) and h['price']>0]
            start='<div class="community-start"><span>Starting from</span><strong>
    inquiry=re.search(r'href="(mailto:[^"]+)"[^>]*>Inquire About (?:Future )?Availability</a>',old)
    href=inquiry.group(1) if inquiry else 'mailto:Justin.McCoy@Lennar.com'
    hero='<section class="hero retired-hero">'+art+'<div class="wrap hero-in community-title"><div class="eyebrow">Lennar Communities</div><h1>'+heading+'</h1><p>'+city+', Florida</p></div></section>'
    content='<main class="section retired-alternatives"><div class="wrap"><a class="pill" href="'+href+'">Inquire About Future Availability</a><h2 style="margin-top:24px">Explore Nearby Communities</h2><div class="community-grid" id="community-results">'+''.join(cards)+'</div><section class="local-search" style="margin-top:32px"><h2>Search by City</h2><nav class="city-links" aria-label="New homes by city">'+city_nav+'<a href="/communities/">All Communities →</a></nav></section></div></main>'
    from html import unescape
    raw_city=c.get('city','')
    context=community_buyer_context(c.get('community') or unescape(name),raw_city,city_slug(raw_city) if city_slug(raw_city) in cities else None,inactive=True)
    # Keep the retired-page shell consistent with the primary community generator.
    # The overview must be the first sibling after the hero, before alternatives.
    actions=community_guide_actions(raw_city,city_slug(raw_city) if city_slug(raw_city) in cities else None)
    marker='<section class="local-search" style="margin-top:32px">'
    assert content.count(marker)==1,file
    content=context+content.replace(marker,actions+marker,1)
    scripts=''.join('<script defer src="/assets/'+n+'"></script>' for n in ('jm-language.js','jm-contact.js') if '/assets/'+n not in head)
    css='<style>.retired-hero .retired-monument{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.retired-hero:has(.retired-monument):after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#071b30e8,#071b3060);pointer-events:none}.retired-hero .hero-in{z-index:1}.retired-overview{max-width:1160px;width:calc(100% - 44px);margin:0 auto;padding:24px 0 0}.retired-overview .sub{margin:0;font-size:16px;line-height:1.65}.retired-alternatives{padding-top:16px}.retired-alternatives #community-results{margin-top:16px}</style>'
    file.write_text(head+'<body>'+header+hero+content+footer+css+scripts+'</body></html>',encoding='utf-8')


# Expose the profile through a static link in the existing homepage content.
# The production crawl audit runs before shared JavaScript navigation is injected.
home=p/'index.html'
home_html=home.read_text()
assert '<footer class="footer">' in home_html
# Keep the profile crawlable through the existing footer identity before shared footer injection.
home_html,n=re.subn(r'(<p class="footer-identity">)© Justin McCoy',r'\1© <a href="/about/" style="color:inherit;text-decoration:none">Justin McCoy</a>',home_html,count=1)
assert n==1,'Missing static footer identity for profile link'
home.write_text(home_html)

# A compact professional profile, generated from the same production shell.
about=p/'about'
about.mkdir(exist_ok=True)
canonical='https://jus3d.com/about/'
title='About Justin McCoy | Lennar Orlando New Home Consultant'
description='Meet Justin McCoy, a Lennar New Home Consultant in Orlando. Get help comparing Central Florida new homes, floor plans and arranging private tours.'
head=base.split('<body>',1)[0]
head=re.sub(r'<meta name="robots"[^>]*>','',head,flags=re.I)
for pattern,value in [(r'<title>.*?</title>','<title>'+escape(title)+'</title>'),(r'<meta name="description"[^>]*>','<meta name="description" content="'+escape(description)+'">'),(r'<link rel="canonical"[^>]*>','<link rel="canonical" href="'+canonical+'">'),(r'<meta property="og:title"[^>]*>','<meta property="og:title" content="'+escape(title)+'">'),(r'<meta property="og:description"[^>]*>','<meta property="og:description" content="'+escape(description)+'">'),(r'<meta property="og:url"[^>]*>','<meta property="og:url" content="'+canonical+'">'),(r'<meta name="twitter:title"[^>]*>','<meta name="twitter:title" content="'+escape(title)+'">'),(r'<meta name="twitter:description"[^>]*>','<meta name="twitter:description" content="'+escape(description)+'">')]:
    head,n=re.subn(pattern,lambda _:value,head,count=1,flags=re.S)
    if not n: head=head.replace('</head>',value+'</head>')
person={'@type':'Person','@id':'https://jus3d.com/#justin-mccoy','name':'Justin McCoy','jobTitle':'New Home Consultant','url':canonical,'image':'https://jus3d.com/assets/justin-mccoy-headshot.webp','worksFor':{'@type':'Organization','name':'Lennar','url':'https://www.lennar.com/'},'sameAs':['https://www.instagram.com/mccoyrealestate/','https://www.linkedin.com/in/justinmccoyrealtor','https://www.facebook.com/JusRealtor']}
schema={'@context':'https://schema.org','@type':'ProfilePage','@id':canonical+'#webpage','url':canonical,'name':title,'description':description,'mainEntity':person,'isPartOf':{'@id':'https://jus3d.com/#website'}}
head=re.sub(r'<script type="application/ld\+json">.*?</script>','',head,flags=re.S)
head=head.replace('</head>','<script type="application/ld+json">'+json.dumps(schema)+'</script><style>.about-profile{margin:0;text-align:center;background:transparent;color:#102d49}.about-profile .about-hero{background:#081b2e;border-bottom:3px solid #d5b174;padding:36px 22px 30px}.about-profile h1{font:400 clamp(32px,5vw,46px)/1.15 Georgia,serif;color:#fff;margin:12px 0}.about-profile p{font-size:16px;line-height:1.7;text-align:left;margin:16px 0}.about-profile .about-portrait{display:block;width:144px;height:144px;object-fit:cover;border-radius:50%;border:2px solid #d5b174;margin:0 auto 16px}.about-profile .about-role{text-align:center;color:#e6c78e;font-size:14px;margin:0 auto;max-width:680px}.about-profile .about-bio{max-width:680px;margin:auto;padding:28px 22px 12px;box-sizing:border-box}.about-profile h2{font:400 25px/1.3 Georgia,serif;text-align:left;margin:0 0 12px;color:#102d49}.about-profile .about-bio h2,.about-profile .about-bio p{text-align:center}.about-profile .about-contact{background:transparent;padding:24px 22px 32px}.about-profile .jm-advisor{background:transparent;color:#102d49;padding:0;max-width:680px;margin:auto}.about-profile .jm-advisor h2{color:#102d49}.about-profile .jm-advisor-actions a:not(.jm-advisor-wa){background:#102d49;color:white}.about-profile .jm-advisor-social a{color:#102d49}.about-profile #about-browse-links{max-width:680px;margin:24px auto 0}.about-profile #about-browse-links a{min-height:44px}</style></head>')
header=re.search(r'<header class="nav">.*?</header>',base,re.S).group()
header=re.sub(r'href="#([^"]+)"',r'href="/#\1"',header)
footer=re.search(r'<footer class="footer">.*?</footer>',base,re.S).group()
fragment=(Path(__file__).resolve().parent/'assets/advisor-section.html').read_text()
# Reuse the original signature and contact actions, without repeating the portrait.
fragment=re.sub(r'<a\b[^>]*class="jm-advisor-portrait-link"[^>]*>\s*<img\b[^>]*>\s*</a>','',fragment,count=1)
fragment=re.sub(r'<div class="jm-advisor-role">.*?</div>','',fragment,count=1,flags=re.S)
body='<main id="main-content"><article class="about-profile"><section class="hero about-hero"><img class="about-portrait" src="/assets/justin-mccoy-headshot.webp" alt="Justin McCoy" width="144" height="144"><h1>About Justin McCoy</h1><p class="about-role">New Home Consultant | Lennar Homes – Orlando Division</p></section><section class="about-bio"><h2>Guiding You Home</h2><p>Buying a home is a big decision, but the process doesn’t have to be complicated.</p><p>With over 18 years of experience in sales, hospitality and customer relationships, I’ve built my career around understanding people, earning their trust and helping them make confident decisions.</p><p>Today, as a New Home Consultant with Lennar, I help families find the right home throughout Central Florida. My approach is simple: provide accurate information, communicate openly and make the experience as seamless as possible.</p><p>Whether you’re purchasing your first home, relocating to Florida or looking for more space for your family, I’m here to help.</p><p>I can help you compare Lennar communities, floor plans, estimated ownership costs and move-in timing, then arrange a private tour or digital sales presentation.</p></section><div class="about-contact">'+fragment+'<nav class="city-links" id="about-browse-links" aria-label="Explore new homes"><a href="/areas/">Explore New Homes by City</a><a href="/communities/">Browse Lennar Communities</a></nav></div></article></main>'
(about/'index.html').write_text(head+'<body>'+header+body+footer+'</body></html>',encoding='utf-8')
if sitemap.exists():
    tree=ET.parse(sitemap)
    root=tree.getroot()
    if canonical not in {e.text for e in root.findall(ns+'url/'+ns+'loc')}:
        ET.SubElement(ET.SubElement(root,ns+'url'),ns+'loc').text=canonical
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
assert body.count('<h1>')==1 and body.count('class="jm-advisor"')==1
print('Generated professional profile:',canonical)
+format(min(prices),',.0f')+'</strong></div>' if prices else ''
            count=len(available)
            count_text=str(count)+(' home available' if count==1 else ' homes available')
            if not count: continue
            cards.append('<article class="community-item">'+art_card+'<div class="community-info"><h3>'+label+'</h3>'+start+'<p>'+count_text+'</p><a href="/communities/'+escape(ident,quote=True)+'.html">Explore Community →</a></div></article>')
    inquiry=re.search(r'href="(mailto:[^"]+)"[^>]*>Inquire About (?:Future )?Availability</a>',old)
    href=inquiry.group(1) if inquiry else 'mailto:Justin.McCoy@Lennar.com'
    hero='<section class="hero retired-hero">'+art+'<div class="wrap hero-in community-title"><div class="eyebrow">Lennar Communities</div><h1>'+heading+'</h1><p>'+city+', Florida</p></div></section>'
    content='<main class="section"><div class="wrap"><h2>Explore your next community</h2><p class="sub">There are currently no homes listed in this community. Contact me for future availability, or explore nearby Lennar communities.</p><a class="pill" href="'+href+'">Inquire About Future Availability</a><h2 style="margin-top:32px">Explore Nearby Communities</h2><div class="results">'+''.join(cards)+'</div><section class="local-search" style="margin-top:32px"><h2>Search by City</h2><nav class="city-links" aria-label="New homes by city">'+city_nav+'<a href="/communities/">All Communities →</a></nav></section></div></main>'
    from html import unescape
    raw_city=c.get('city','')
    context=community_buyer_context(c.get('community') or unescape(name),raw_city,city_slug(raw_city) if city_slug(raw_city) in cities else None,inactive=True)
    # Keep the retired-page shell consistent with the primary community generator.
    # The overview must be the first sibling after the hero, before alternatives.
    actions=community_guide_actions(raw_city,city_slug(raw_city) if city_slug(raw_city) in cities else None)
    marker='<section class="local-search" style="margin-top:32px">'
    assert content.count(marker)==1,file
    content=context+content.replace(marker,actions+marker,1)
    scripts=''.join('<script defer src="/assets/'+n+'"></script>' for n in ('jm-language.js','jm-contact.js') if '/assets/'+n not in head)
    css='<style>.retired-hero .retired-monument{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.retired-hero:has(.retired-monument):after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#071b30e8,#071b3060);pointer-events:none}.retired-hero .hero-in{z-index:1}.results .home .pill{margin-top:16px}</style>'
    file.write_text(head+'<body>'+header+hero+content+footer+css+scripts+'</body></html>',encoding='utf-8')


# Expose the profile through a static link in the existing homepage content.
# The production crawl audit runs before shared JavaScript navigation is injected.
home=p/'index.html'
home_html=home.read_text()
assert '<footer class="footer">' in home_html
# Keep the profile crawlable through the existing footer identity before shared footer injection.
home_html,n=re.subn(r'(<p class="footer-identity">)© Justin McCoy',r'\1© <a href="/about/" style="color:inherit;text-decoration:none">Justin McCoy</a>',home_html,count=1)
assert n==1,'Missing static footer identity for profile link'
home.write_text(home_html)

# A compact professional profile, generated from the same production shell.
about=p/'about'
about.mkdir(exist_ok=True)
canonical='https://jus3d.com/about/'
title='About Justin McCoy | Lennar Orlando New Home Consultant'
description='Meet Justin McCoy, a Lennar New Home Consultant in Orlando. Get help comparing Central Florida new homes, floor plans and arranging private tours.'
head=base.split('<body>',1)[0]
head=re.sub(r'<meta name="robots"[^>]*>','',head,flags=re.I)
for pattern,value in [(r'<title>.*?</title>','<title>'+escape(title)+'</title>'),(r'<meta name="description"[^>]*>','<meta name="description" content="'+escape(description)+'">'),(r'<link rel="canonical"[^>]*>','<link rel="canonical" href="'+canonical+'">'),(r'<meta property="og:title"[^>]*>','<meta property="og:title" content="'+escape(title)+'">'),(r'<meta property="og:description"[^>]*>','<meta property="og:description" content="'+escape(description)+'">'),(r'<meta property="og:url"[^>]*>','<meta property="og:url" content="'+canonical+'">'),(r'<meta name="twitter:title"[^>]*>','<meta name="twitter:title" content="'+escape(title)+'">'),(r'<meta name="twitter:description"[^>]*>','<meta name="twitter:description" content="'+escape(description)+'">')]:
    head,n=re.subn(pattern,lambda _:value,head,count=1,flags=re.S)
    if not n: head=head.replace('</head>',value+'</head>')
person={'@type':'Person','@id':'https://jus3d.com/#justin-mccoy','name':'Justin McCoy','jobTitle':'New Home Consultant','url':canonical,'image':'https://jus3d.com/assets/justin-mccoy-headshot.webp','worksFor':{'@type':'Organization','name':'Lennar','url':'https://www.lennar.com/'},'sameAs':['https://www.instagram.com/mccoyrealestate/','https://www.linkedin.com/in/justinmccoyrealtor','https://www.facebook.com/JusRealtor']}
schema={'@context':'https://schema.org','@type':'ProfilePage','@id':canonical+'#webpage','url':canonical,'name':title,'description':description,'mainEntity':person,'isPartOf':{'@id':'https://jus3d.com/#website'}}
head=re.sub(r'<script type="application/ld\+json">.*?</script>','',head,flags=re.S)
head=head.replace('</head>','<script type="application/ld+json">'+json.dumps(schema)+'</script><style>.about-profile{margin:0;text-align:center;background:transparent;color:#102d49}.about-profile .about-hero{background:#081b2e;border-bottom:3px solid #d5b174;padding:36px 22px 30px}.about-profile h1{font:400 clamp(32px,5vw,46px)/1.15 Georgia,serif;color:#fff;margin:12px 0}.about-profile p{font-size:16px;line-height:1.7;text-align:left;margin:16px 0}.about-profile .about-portrait{display:block;width:144px;height:144px;object-fit:cover;border-radius:50%;border:2px solid #d5b174;margin:0 auto 16px}.about-profile .about-role{text-align:center;color:#e6c78e;font-size:14px;margin:0 auto;max-width:680px}.about-profile .about-bio{max-width:680px;margin:auto;padding:28px 22px 12px;box-sizing:border-box}.about-profile h2{font:400 25px/1.3 Georgia,serif;text-align:left;margin:0 0 12px;color:#102d49}.about-profile .about-bio h2,.about-profile .about-bio p{text-align:center}.about-profile .about-contact{background:transparent;padding:24px 22px 32px}.about-profile .jm-advisor{background:transparent;color:#102d49;padding:0;max-width:680px;margin:auto}.about-profile .jm-advisor h2{color:#102d49}.about-profile .jm-advisor-actions a:not(.jm-advisor-wa){background:#102d49;color:white}.about-profile .jm-advisor-social a{color:#102d49}.about-profile #about-browse-links{max-width:680px;margin:24px auto 0}.about-profile #about-browse-links a{min-height:44px}</style></head>')
header=re.search(r'<header class="nav">.*?</header>',base,re.S).group()
header=re.sub(r'href="#([^"]+)"',r'href="/#\1"',header)
footer=re.search(r'<footer class="footer">.*?</footer>',base,re.S).group()
fragment=(Path(__file__).resolve().parent/'assets/advisor-section.html').read_text()
# Reuse the original signature and contact actions, without repeating the portrait.
fragment=re.sub(r'<a\b[^>]*class="jm-advisor-portrait-link"[^>]*>\s*<img\b[^>]*>\s*</a>','',fragment,count=1)
fragment=re.sub(r'<div class="jm-advisor-role">.*?</div>','',fragment,count=1,flags=re.S)
body='<main id="main-content"><article class="about-profile"><section class="hero about-hero"><img class="about-portrait" src="/assets/justin-mccoy-headshot.webp" alt="Justin McCoy" width="144" height="144"><h1>About Justin McCoy</h1><p class="about-role">New Home Consultant | Lennar Homes – Orlando Division</p></section><section class="about-bio"><h2>Guiding You Home</h2><p>Buying a home is a big decision, but the process doesn’t have to be complicated.</p><p>With over 18 years of experience in sales, hospitality and customer relationships, I’ve built my career around understanding people, earning their trust and helping them make confident decisions.</p><p>Today, as a New Home Consultant with Lennar, I help families find the right home throughout Central Florida. My approach is simple: provide accurate information, communicate openly and make the experience as seamless as possible.</p><p>Whether you’re purchasing your first home, relocating to Florida or looking for more space for your family, I’m here to help.</p><p>I can help you compare Lennar communities, floor plans, estimated ownership costs and move-in timing, then arrange a private tour or digital sales presentation.</p></section><div class="about-contact">'+fragment+'<nav class="city-links" id="about-browse-links" aria-label="Explore new homes"><a href="/areas/">Explore New Homes by City</a><a href="/communities/">Browse Lennar Communities</a></nav></div></article></main>'
(about/'index.html').write_text(head+'<body>'+header+body+footer+'</body></html>',encoding='utf-8')
if sitemap.exists():
    tree=ET.parse(sitemap)
    root=tree.getroot()
    if canonical not in {e.text for e in root.findall(ns+'url/'+ns+'loc')}:
        ET.SubElement(ET.SubElement(root,ns+'url'),ns+'loc').text=canonical
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
assert body.count('<h1>')==1 and body.count('class="jm-advisor"')==1
print('Generated professional profile:',canonical)
