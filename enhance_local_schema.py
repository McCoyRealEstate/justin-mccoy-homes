"""Connect canonical city pages to verified communities and the site publisher."""
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from city_directory import city_routes, city_slug
from enhance_search_schema import ORIGIN

MARKER = '<!-- JUS3D_LOCAL_SCHEMA -->'
PERSON = ORIGIN + '/#justin-mccoy'

def graphs(feed, urls):
    communities = feed['communities']
    cities = city_routes(communities)
    places = []
    for slug, label in cities.items():
        url = ORIGIN + '/areas/' + slug + '.html'
        if url not in urls:
            continue
        city = {'@type':'City','@id':url+'#city','name':label,'url':url,
                'containedInPlace':{'@type':'State','name':'Florida','containedInPlace':{'@type':'Country','name':'United States'}}}
        refs = sorted({ORIGIN+'/communities/'+c['id']+'.html' for c in communities
                       if city_slug(c['city']) == slug and c.get('availability_state') not in ('retired','sold_out')} & urls)
        city['containsPlace'] = [{'@id':r+'#community'} for r in refs]
        places.append({'@id':city['@id']})
        yield url, [city, {'@id':url+'#webpage','about':{'@id':city['@id']},
                          'publisher':{'@id':PERSON}}]
    if places and ORIGIN+'/' in urls:
        yield ORIGIN+'/', [{'@type':'Person','@id':PERSON,'subjectOf':[{'@id':p['@id'].removesuffix('#city')+'#webpage'} for p in places]}]

def enhance(root, snapshot):
    root = Path(root)
    feed = json.loads(Path(snapshot).read_text(encoding='utf-8'))
    urls = {e.text for e in ET.parse(root/'sitemap.xml').findall('.//{*}loc')}
    count = 0
    for url, nodes in graphs(feed, urls):
        rel = url.removeprefix(ORIGIN).lstrip('/')
        file = root/(rel or 'index.html')
        html = file.read_text(encoding='utf-8')
        payload = json.dumps({'@context':'https://schema.org','@graph':nodes},separators=(',',':')).replace('<',r'\u003c')
        html = re.sub(re.escape(MARKER)+r'<script type="application/ld\+json">.*?</script>','',html,flags=re.S)
        assert '</head>' in html, url
        file.write_text(html.replace('</head>',MARKER+'<script type="application/ld+json">'+payload+'</script></head>',1),encoding='utf-8')
        count += 1
    assert count > 1, 'No geographic city graphs generated'
    print('Geographic relationship pages:',count)

if __name__ == '__main__':
    enhance(sys.argv[1],sys.argv[2])
