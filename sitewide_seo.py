"""Apply nonvisual, route-specific SEO policy and validate the final production artifact."""
import argparse, json, re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from collections import Counter
from bs4 import BeautifulSoup
from audit_crawl_links import audit
from city_directory import city_slug
from seo_copy import city_search_title, community_search_title

ORIGIN='https://jus3d.com'
NS='http://www.sitemaps.org/schemas/sitemap/0.9'
# Public informational page: intentionally discoverable. Transactional/personal
# tools remain noindex; they still receive useful metadata for people and sharing.
PUBLIC={
    '/realtors/':('Lennar Orlando Realtor Resources | Justin McCoy','Lennar Orlando resources for real estate agents: explore current new homes, share buyer collections and arrange client tours with Justin McCoy.')
}
PRIVATE={
    '/appointments/':('Schedule a New Home Tour | Justin McCoy','Arrange a private Lennar new home tour or digital sales presentation in Central Florida with New Home Consultant Justin McCoy.'),
    '/home-finder/':('Intelligent Home Finder | Justin McCoy','Match your preferences to available Lennar Orlando homes, compare floor plans and explore property details with the Intelligent Home Finder.'),
    '/compare/':('Compare Homes | Justin McCoy','Compare up to three Lennar new homes side by side, including home features and illustrative ownership costs.'),
    '/collections/':('My Favorites | Justin McCoy','Save favorite Central Florida new homes and share a personalized collection of Lennar homes with friends, family or buyers.')
}
MARKER='JUS3D_SITEWIDE_SEO'
# One stable professional entity, independent of individual property inventory.
PERSON_ID=ORIGIN+'/#justin-mccoy'
WEBSITE_ID=ORIGIN+'/#website'
PROFILE_URL=ORIGIN+'/about/'
SOCIAL_PROFILES=(
    'https://www.instagram.com/mccoyrealestate/',
    'https://www.linkedin.com/in/justinmccoyrealtor',
    'https://www.facebook.com/JusRealtor',
)
PERSON={
    '@type':'Person','@id':PERSON_ID,'name':'Justin McCoy',
    'jobTitle':'New Home Consultant','url':PROFILE_URL,
    'image':ORIGIN+'/assets/justin-mccoy-headshot.webp',
    'telephone':'+1-689-321-6555',
    'worksFor':{'@type':'Organization','name':'Lennar','url':'https://www.lennar.com/'},
    'sameAs':list(SOCIAL_PROFILES),
    'description':'New Home Consultant with Lennar in the Orlando Division, helping buyers explore new construction homes across Central Florida.',
    'knowsAbout':['New construction homes','Lennar Orlando communities','New home floor plans'],
}
WEBSITE={'@type':'WebSite','@id':WEBSITE_ID,'name':'Justin McCoy | New Home Consultant','url':ORIGIN+'/', 'publisher':{'@id':PERSON_ID}}
AUTHORITY_MARKER='JUS3D_PROFESSIONAL_ENTITY'
PAGE_TYPES={'WebPage','CollectionPage','ProfilePage','AboutPage'}
def schema_nodes(value):
    if isinstance(value,dict):
        yield value
        for item in value.values():
            yield from schema_nodes(item)
    elif isinstance(value,list):
        for item in value:
            yield from schema_nodes(item)
def normalize_authority(head,route):
    old=head.find('script',id=AUTHORITY_MARKER)
    if old: old.decompose()
    # Keep existing city, community, breadcrumb and residence relationships.
    # Normalize fully described Person nodes; retain relationship-only nodes.
    for block in head.find_all('script',type='application/ld+json'):
        data=json.loads(block.string or block.get_text())
        for node in list(schema_nodes(data)):
            if node.get('@id')==PERSON_ID and node.get('@type')=='Person' and node.get('name'):
                node.update(PERSON)
            if node.get('@type') in PAGE_TYPES and node.get('url')==ORIGIN+route:
                node['@id']=ORIGIN+route+'#webpage'
                node['publisher']={'@id':PERSON_ID}
                node['isPartOf']={'@id':WEBSITE_ID}
            if node.get('@id')==WEBSITE_ID and node.get('@type')=='WebSite':
                node.update(WEBSITE)
        block.string=json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    # Ensure references resolve on the same document, including directory and realtor pages.
    # Retain the full inline Person on ProfilePage for profile consumers.
    nodes=[n for block in head.find_all('script',type='application/ld+json') for n in schema_nodes(json.loads(block.string or block.get_text()))]
    missing=[]
    for entity in (PERSON,WEBSITE):
        if not any(n.get('@id')==entity['@id'] and n.get('@type')==entity['@type'] and n.get('name') for n in nodes):
            missing.append(entity)
    if missing:
        block=head.new_tag('script',type='application/ld+json',id=AUTHORITY_MARKER)
        block.string=json.dumps({'@context':'https://schema.org','@graph':missing},ensure_ascii=True,separators=(',',':'))
        head.append(block)

def validate_authority(head,route):
    nodes=[n for b in head.find_all('script',type='application/ld+json') for n in schema_nodes(json.loads(b.string or b.get_text()))]
    page=[n for n in nodes if n.get('@id')==ORIGIN+route+'#webpage' and n.get('@type') in PAGE_TYPES]
    assert page and all(n.get('publisher',{}).get('@id')==PERSON_ID and n.get('isPartOf',{}).get('@id')==WEBSITE_ID for n in page),('Missing page identity',route)
    people=[n for n in nodes if n.get('@id')==PERSON_ID and n.get('@type')=='Person' and n.get('name')]
    for person in people:
        assert all(person.get(k)==v for k,v in PERSON.items()),('Inconsistent professional entity',route)
    assert people,('Missing local professional entity definition',route)
    websites=[n for n in nodes if n.get('@id')==WEBSITE_ID and n.get('@type')=='WebSite' and n.get('name')]
    assert websites,('Missing local website entity definition',route)
    assert all(all(n.get(k)==v for k,v in WEBSITE.items()) for n in websites),('Inconsistent website entity',route)
    if route=='/about/':
        assert any(n.get('@type')=='ProfilePage' and n.get('mainEntity',{}).get('@id')==PERSON_ID for n in page),route
CONTENT_MARKER='JUS3D_VISIBLE_CONTENT_GRAPH'
def visible_content_graph(doc,route,routes):
    """Describe existing visible content only; never create new listing claims."""
    if route in ('/areas/','/communities/'):
        prefix='/areas/' if route=='/areas/' else '/communities/'
        selector='main nav.city-links a' if route=='/areas/' else '#community-results h3 a.community-name-link'
        items=[]
        seen=set()
        for link in doc.select(selector):
            href=link.get('href','')
            name=link.get_text(' ',strip=True).removesuffix('→').strip()
            assert href.startswith(prefix) and href.endswith('.html') and href in routes and name,(route,href,name)
            assert href not in seen,('Duplicate directory destination',route,href)
            seen.add(href)
            items.append({'@type':'ListItem','position':len(items)+1,'item':{'@type':'WebPage','name':name,'url':ORIGIN+href}})
        if not items:
            return None
        return {'@id':ORIGIN+route+'#webpage','mainEntity':{'@type':'ItemList','itemListElement':items,'numberOfItems':len(items)}}
    if route.startswith('/communities/') and route.endswith('.html'):
        if doc.h1 and 'still interested in ' in doc.h1.get_text().lower():
            return None
        names={}
        for span in doc.select('#community-buyer-context [data-seo-plan-examples]'):
            for name in span.get_text(strip=True).split(', '):
                name=name.strip()
                if name:
                    names.setdefault(name.casefold(),name)
        if names:
            return {'@id':ORIGIN+route+'#webpage','mentions':[{'@type':'Thing','name':name} for name in names.values()]}
    return None

def normalize_visible_content(head,doc,route,routes):
    old=head.find('script',id=CONTENT_MARKER)
    if old: old.decompose()
    graph=visible_content_graph(doc,route,routes)
    if graph:
        block=head.new_tag('script',type='application/ld+json',id=CONTENT_MARKER)
        block.string=json.dumps({'@context':'https://schema.org',**graph},ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
        head.append(block)

def validate_visible_content(head,doc,route,routes):
    graph=visible_content_graph(doc,route,routes)
    blocks=head.find_all('script',id=CONTENT_MARKER)
    assert len(blocks)==int(graph is not None),('Visible content graph missing or stale',route)
    if graph:
        assert json.loads(blocks[0].string)=={'@context':'https://schema.org',**graph},('Visible content graph mismatch',route)

def head_parts(html):
    m=re.search(r'<head\b[^>]*>(.*?)</head\s*>',html,re.I|re.S)
    if not m: raise ValueError('Missing head')
    return m,BeautifulSoup(m.group(1),'html.parser')
def get_meta(head,key,attr='name'):
    return [x.get('content','').strip() for x in head.find_all('meta',attrs={attr:key})]
def meta(head,key,value,attr='name'):
    for old in head.find_all('meta',attrs={attr:key}): old.decompose()
    head.append(head.new_tag('meta',attrs={attr:key,'content':value}))
def canonical(head,url):
    for old in head.select('link[rel="canonical"]'): old.decompose()
    head.append(head.new_tag('link',rel='canonical',href=url))
def set_title(head,value):
    for old in head.find_all('title'): old.decompose()
    t=head.new_tag('title'); t.string=value; head.append(t)
def route_file(root,route):
    u=urlsplit(route)
    if u.scheme or u.netloc or u.query or u.fragment or any(p in ('.','..') for p in u.path.split('/')):
        raise ValueError('Unsafe route: '+route)
    path=root/(u.path.lstrip('/')+('index.html' if u.path.endswith('/') else ''))
    if not path.resolve().is_relative_to(root.resolve()): raise ValueError(route)
    return path
def sitemap_routes(root):
    tree=ET.parse(root/'sitemap.xml')
    urls=[e.text or '' for e in tree.findall('.//{*}loc')]
    assert len(urls)==len(set(urls)), 'Duplicate sitemap URLs'
    routes=[]
    for url in urls:
        u=urlsplit(url)
        assert u.scheme=='https' and u.netloc=='jus3d.com' and not u.query and not u.fragment,url
        assert route_file(root,u.path).is_file(),url
        routes.append(u.path)
    return tree,routes
def schema_valid(head,route):
    blocks=head.find_all('script',type='application/ld+json')
    assert blocks,('Missing structured data',route)
    for b in blocks:
        data=json.loads(b.string or b.get_text())
        assert isinstance(data,(dict,list)),route
def apply(root):
    root=Path(root)
    tree,routes=sitemap_routes(root)
    for route in PUBLIC:
        assert route_file(root,route).is_file(),route
        if route not in routes:
            ET.SubElement(ET.SubElement(tree.getroot(),'{'+NS+'}url'),'{'+NS+'}loc').text=ORIGIN+route
            routes.append(route)
    ET.register_namespace('',NS)
    tree.write(root/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    # Existing share cards for favorites and comparisons have deliberately
    # distinct social headlines. Preserve those and all existing image tags.
    for route in sorted(set(routes)|set(PRIVATE)):
        path=route_file(root,route)
        raw=path.read_text(encoding='utf-8')
        m,head=head_parts(raw)
        if route in PUBLIC or route in PRIVATE:
            title,description=(PUBLIC if route in PUBLIC else PRIVATE)[route]
            set_title(head,title)
            meta(head,'description',description)
            canonical(head,ORIGIN+route)
            for tag in head.find_all('meta',attrs={'name':re.compile(r'^(robots|googlebot)$',re.I)}):
                tag.decompose()
            if route in PRIVATE: meta(head,'robots','noindex,follow')
            else:
                block=head.new_tag('script',type='application/ld+json',id=MARKER)
                old=head.find('script',id=MARKER)
                if old: old.decompose()
                block.string=json.dumps({'@context':'https://schema.org','@type':'WebPage','@id':ORIGIN+route+'#webpage','url':ORIGIN+route,'name':title,'description':description,'isPartOf':{'@id':ORIGIN+'/#website'},'publisher':{'@id':ORIGIN+'/#justin-mccoy'}},separators=(',',':'))
                head.append(block)
        else:
            titles=head.find_all('title')
            desc=get_meta(head,'description')
            assert len(titles)==1 and len(desc)==1 and desc[0],route
            title,description=titles[0].get_text(strip=True),desc[0]
        if route not in ('/compare/','/collections/'):
            meta(head,'og:title',title,'property')
            meta(head,'og:description',description,'property')
            meta(head,'og:url',ORIGIN+route,'property')
            meta(head,'twitter:title',title)
            meta(head,'twitter:description',description)
        if route in routes:
            normalize_authority(head,route)
            normalize_visible_content(head,BeautifulSoup(raw,'html.parser'),route,routes)
        path.write_text(raw[:m.start(1)]+str(head)+raw[m.end(1):],encoding='utf-8')
    return validate(root)
def validate(root):
    root=Path(root)
    _,routes=sitemap_routes(root)
    assert '/' in routes and '/about/' in routes and '/areas/' in routes and '/communities/' in routes
    assert set(PUBLIC)<=set(routes)
    assert not set(PRIVATE)&set(routes)
    assert 'Sitemap: https://jus3d.com/sitemap.xml' in (root/'robots.txt').read_text()
    # Every generated local route must be indexed or explicitly classified.
    for folder in ('areas','communities'):
        for p in (root/folder).glob('*.html'):
            route='/'+p.relative_to(root).as_posix().removesuffix('index.html')
            assert route in routes,('Local page omitted from sitemap',route)
    for p in root.glob('*/index.html'):
        if p.parent.name in ('assets','data','docs','preview','admin','command-center','.github','tests'): continue
        route='/'+p.parent.name+'/'
        assert route in routes or route in PRIVATE,('Unclassified public page',route)
    report=[]
    for route in sorted(set(routes)|set(PRIVATE)):
        raw=route_file(root,route).read_text(encoding='utf-8')
        _,head=head_parts(raw)
        titles=head.find_all('title')
        descriptions=get_meta(head,'description')
        assert len(titles)==1 and titles[0].get_text(strip=True),route
        assert len(descriptions)==1 and descriptions[0],route
        title=titles[0].get_text(strip=True); desc=descriptions[0]
        assert [x.get('href') for x in head.select('link[rel="canonical"]')]==[ORIGIN+route],route
        robots=' '.join(get_meta(head,'robots')+get_meta(head,'googlebot')).lower()
        blocked=bool(re.search(r'\b(noindex|none)\b',robots))
        assert blocked==(route in PRIVATE),('Index policy mismatch',route,robots)
        if route in routes:
            assert get_meta(head,'og:title','property')==[title],route
            assert get_meta(head,'og:description','property')==[desc],route
            assert get_meta(head,'twitter:title')==[title],route
            assert get_meta(head,'twitter:description')==[desc],route
            schema_valid(head,route)
            validate_authority(head,route)
        # Report length and alt-attribute gaps instead of inventing image
        # descriptions or enforcing arbitrary snippet lengths.
        doc=BeautifulSoup(raw,'html.parser')
        if route in routes:
            validate_visible_content(head,doc,route,routes)
        if route=='/communities/':
            assert title=='Lennar Communities Near Orlando | Justin McCoy',route
            for card in doc.select('#community-results .community-item'):
                name_link=card.select_one('h3 a.community-name-link')
                cta=card.select_one('.community-info > a')
                assert name_link and cta and name_link.get_text(strip=True),route
                assert name_link.get('href')==cta.get('href') and name_link.get('href') in routes,route
        if route=='/areas/':
            assert title=='New Homes by City Near Orlando | Justin McCoy',route
            assert doc.select_one('.hero h1').get_text(strip=True)=='Explore by City',route
        if route.startswith('/areas/') and route.endswith('.html'):
            city_heading=doc.select_one('.hero h1')
            assert city_heading,route
            city=city_heading.get_text(strip=True).removesuffix(', Florida')
            assert title==city_search_title(city),(route,title)
        if route.startswith('/communities/') and route.endswith('.html'):
            context=doc.select('#community-buyer-context')
            assert len(context)==1,('Missing community buyer context',route)
            assert not context[0].select('h2'),('Unwanted community context heading',route)
            assert not context[0].select('[data-nextgen-context]'),('Unwanted NextGen overview',route)
            retired=bool(doc.h1 and doc.h1.get_text(strip=True).lower().startswith('still interested in '))
            paragraphs=context[0].select('p.sub')
            assert len(paragraphs)==1,route
            assert not context[0].select('[data-seo-plan-examples]'),route
            assert 'Review floor plans, construction status and estimated ownership costs' not in context[0].get_text(),route
            assert 'Floor plan examples:' not in context[0].get_text(),route
            if retired:
                assert paragraphs[0].get_text(strip=True),route
                assert len(doc.find_all('h2',string='Explore Nearby Communities'))==1,route
                assert not doc.find_all('h2',string='Explore your next community'),route
                assert doc.select('#community-results.community-grid .community-item .community-info a'),route
            assert not context[0].select('nav a'),route
            actions=doc.select('#community-guide-actions')
            assert len(actions)==1,route
            links=actions[0].select('nav a')
            assert len(links)==2 and links[1].get('href')=='/about/',route
            assert links[1].get_text(strip=True)=='Meet your New Home Consultant',route
            href=links[0].get('href')
            label=links[0].get_text(strip=True)
            assert href in routes and href.startswith('/areas/'),(route,href)
            if href=='/areas/':
                assert label=='Browse by City',route
            else:
                assert label.startswith('Browse all Homes in '),route
                assert city_slug(label.removeprefix('Browse all Homes in '))==Path(href).stem,route
            previous=actions[0].find_previous_sibling()
            peers=doc.select_one('#other-communities')
            if peers:
                assert previous==peers,('Actions must follow related communities',route)
            elif doc.h1 and 'still interested in ' in doc.h1.get_text().lower():
                assert actions[0].find_previous('h2',string='Explore Nearby Communities'),route
            else:
                assert previous and 'inventory-first' in previous.get('class',[]),route
            if doc.h1 and 'still interested in ' in doc.h1.get_text().lower():
                assert not context[0].select('[data-seo-plan-examples]'),route
            else:
                location=doc.select_one('.hero .community-location')
                assert location and doc.h1,route
                city=location.get_text(strip=True).lstrip('●').strip().removesuffix(', Florida')
                assert title==community_search_title(doc.h1.get_text(strip=True),city),(route,title,city)
        if route.startswith('/areas/') and route.endswith('.html') and doc.select_one('#city-community-seo'):
            section=doc.select_one('#city-community-seo')
            heading=section.select_one('h2').get_text(strip=True)
            assert heading.startswith('Communities in '),route
            assert not section.select('p'),('Unwanted city community introduction',route)
            assert section.select('nav.city-links a'),route
        if route=='/about/':
            assert {a.get('href') for a in doc.select('#about-browse-links a')}=={'/areas/','/communities/'},route
        imgs=doc.find_all('img')
        report.append({'route':route,'indexable':route in routes,'title':title,'description':desc,'description_length':len(desc),'image_count':len(imgs),'missing_alt':sum(not x.has_attr('alt') for x in imgs),'h1_count':len(doc.find_all('h1'))})
    for field in ('title','description'):
        counts=Counter(x[field].casefold() for x in report if x['indexable'])
        assert all(n==1 for n in counts.values()),('Duplicate indexable '+field,[v for v,n in counts.items() if n>1])
    shares=0
    for p in (root/'homes').glob('*.html'):
        _,head=head_parts(p.read_text(encoding='utf-8'))
        assert 'noindex' in ' '.join(get_meta(head,'robots')).lower(),p
        assert '/homes/'+p.name not in routes,p
        assert len(get_meta(head,'description'))==1,p
        shares+=1
    crawl_metrics=audit(root,include_metrics=True)
    for page in report:
        if page['indexable']:
            page.update(crawl_metrics[ORIGIN+page['route']])
    return {'indexable_pages':len(routes),'utility_pages':len(PRIVATE),'property_share_pages':shares,'pages':report,'professional_entity_pages_verified':len(routes),'missing_alt_count':sum(x['missing_alt'] for x in report),'max_indexable_click_depth':max(x['click_depth'] for x in crawl_metrics.values()),'indexable_pages_over_three_clicks':sum(x['click_depth']>3 for x in crawl_metrics.values())}
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--report',required=True)
    args=parser.parse_args()
    result=validate(args.root) if args.check else apply(args.root)
    Path(args.report).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('Sitewide SEO gate:',json.dumps({k:v for k,v in result.items() if k!='pages'}))
