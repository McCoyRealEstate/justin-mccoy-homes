"""Describe verified community and residence relationships without inventing offers."""
import json
from pathlib import Path
import re
import sys
from html.parser import HTMLParser
from enhance_search_schema import ORIGIN
from city_directory import city_slug
from xml.etree import ElementTree as ET

MARKER = '<!-- JUS3D_COMMUNITY_SCHEMA -->'
ACTIVE = {'Move-in ready', 'Under construction', 'Coming soon'}

class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lots = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'article' and 'home-card' in a.get('class','').split() and a.get('data-homesite'):
            self.lots.add(a['data-homesite'])

def graph_for(c, homes, url, city_url, visible_lots):
    place = {'@type':'Place','@id':url+'#community','name':c['community'],
             'containedInPlace':{'@type':'City','name':c['city'],
                 'containedInPlace':{'@type':'State','name':'Florida'}}}
    if city_url:
        place['containedInPlace']['url'] = city_url
    nodes = [place]
    items = []
    seen = set()
    for h in homes:
        lot = str(h.get('lot') or '')
        if not lot or lot in seen or lot not in visible_lots or h.get('community_id') != c['id'] or h.get('availability') not in ACTIVE:
            continue
        seen.add(lot)
        from urllib.parse import quote
        ident = url+'#home-'+quote(lot,safe='')
        residence = {'@type':'Residence','@id':ident,
                     'name':str(h.get('plan') or 'Home')+' — '+c['community'],
                     'containedInPlace':{'@id':place['@id']}}
        if h.get('address'):
            residence['address'] = {'@type':'PostalAddress','streetAddress':h['address'],
                'addressLocality':c['city'],'addressRegion':'FL','addressCountry':'US'}
        sqft = h.get('sqft')
        if type(sqft) in (int,float) and sqft > 0:
            residence['floorSize'] = {'@type':'QuantitativeValue','value':sqft,'unitCode':'FTK'}
        nodes.append(residence)
        items.append({'@type':'ListItem','position':len(items)+1,'item':{'@id':ident}})
    page = {'@id':url+'#webpage','about':{'@id':place['@id']}}
    if items:
        listing = {'@type':'ItemList','@id':url+'#verified-homes','numberOfItems':len(items),'itemListElement':items}
        nodes.append(listing)
        page['mainEntity'] = {'@id':listing['@id']}
    nodes.append(page)
    return {'@context':'https://schema.org','@graph':nodes}

def enhance(root, snapshot):
    root = Path(root)
    feed = json.loads(Path(snapshot).read_text())
    urls = {e.text for e in ET.parse(root/'sitemap.xml').findall('.//{*}loc')}
    count = 0
    for c in feed['communities']:
        ident = c['id']
        if not re.fullmatch(r'[a-zA-Z0-9_-]+',ident):
            raise ValueError('Invalid community ID')
        url = ORIGIN+'/communities/'+ident+'.html'
        if url not in urls:
            continue
        file = root/'communities'/(ident+'.html')
        html = file.read_text()
        cards = Cards()
        cards.feed(html)
        city_url = ORIGIN+'/areas/'+city_slug(c['city'])+'.html'
        graph = graph_for(c, feed['homes'], url, city_url if city_url in urls else None, cards.lots)
        payload = json.dumps(graph,separators=(',',':')).replace('<',r'\u003c')
        html = re.sub(re.escape(MARKER)+r'<script type="application/ld\+json">.*?</script>','',html,flags=re.S)
        assert '</head>' in html
        file.write_text(html.replace('</head>',MARKER+'<script type="application/ld+json">'+payload+'</script></head>',1))
        count += 1
    assert count, 'No community schema generated'
    print('Verified community relationship graphs:',count)

if __name__ == '__main__':
    enhance(sys.argv[1],sys.argv[2])
