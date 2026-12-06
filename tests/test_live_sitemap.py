import unittest
from audit_live_sitemap import inspect, ORIGIN
from sitewide_seo import normalize_authority, head_parts, normalize_visible_content, CONTENT_MARKER
from bs4 import BeautifulSoup
import json

class LiveAuditTest(unittest.TestCase):
    def test_valid_and_invalid_metadata(self):
        url=ORIGIN+'/'
        version='0123456789ab'
        html='<html><head><title>Home</title><meta name="description" content="Homes"><link rel="canonical" href="'+url+'"><script type="application/ld+json">{"@type":"WebPage"}</script><link rel="icon" type="image/png" sizes="192x192" href="/favicon.png?v='+version+'"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v='+version+'"></head></html>'
        self.assertEqual(inspect(url,html,{},version),[])
        self.assertIn('Invalid JSON-LD',inspect(url,html.replace('{"@type":"WebPage"}','bad'),{},version))
        self.assertIn('Indexing blocked',inspect(url,html,{'X-Robots-Tag':'noindex'},version))
        self.assertIn('Canonical mismatch',inspect(url,html.replace(url,url+'other'),{},version))

        self.assertIn('Missing or conflicting headshot favicon',inspect(url,html.replace('/favicon.png','/favicon.svg'),{},version))
        self.assertIn('Missing or conflicting headshot favicon',inspect(url,html.replace('</head>','<link rel="shortcut icon" href="/old.ico"></head>'),{},version))

    def test_production_professional_entity(self):
        url=ORIGIN+'/'
        version='0123456789ab'
        html='<html><head><title>Home</title><meta name="description" content="Homes"><link rel="canonical" href="'+url+'"><script type="application/ld+json">'+json.dumps({'@context':'https://schema.org','@type':'WebPage','url':url})+'</script><link rel="icon" type="image/png" sizes="192x192" href="/favicon.png?v='+version+'"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v='+version+'"></head></html>'
        self.assertTrue(any('Professional entity validation failed' in i for i in inspect(url,html,{},version,require_authority=True)))
        m,head=head_parts(html)
        normalize_authority(head,'/')
        fixed=html[:m.start(1)]+str(head)+html[m.end(1):]
        self.assertEqual(inspect(url,fixed,{},version,require_authority=True),[])

    def test_production_visible_content_graph(self):
        route='/areas/'
        url=ORIGIN+route
        version='0123456789ab'
        routes=frozenset([route,'/areas/st-cloud.html'])
        doc=BeautifulSoup('<html><head><title>Cities</title><meta name="description" content="Cities"><link rel="canonical" href="'+url+'"><link rel="icon" type="image/png" sizes="192x192" href="/favicon.png?v='+version+'"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v='+version+'"></head><body><main><nav class="city-links"><a href="/areas/st-cloud.html">St. Cloud, FL</a></nav></main></body></html>','html.parser')
        page=doc.new_tag('script',type='application/ld+json')
        page.string=json.dumps({'@context':'https://schema.org','@type':'CollectionPage','url':url})
        doc.head.append(page)
        normalize_authority(doc.head,route)
        def issues():
            return inspect(url,str(doc),{},version,require_authority=True,sitemap_routes=routes)
        self.assertTrue(any('Visible content graph validation failed' in i for i in issues()))
        normalize_visible_content(doc.head,doc,route,routes)
        self.assertEqual(issues(),[])
        doc.select_one('nav a').string='Wrong name'
        self.assertTrue(any('Visible content graph validation failed' in i for i in issues()))
        doc.select_one('nav a')['href']='/areas/missing.html'
        self.assertTrue(any('Visible content graph validation failed' in i for i in issues()))
        doc.select_one('nav a')['href']='/areas/st-cloud.html'
        doc.select_one('nav a').string='St. Cloud, FL'
        duplicate=doc.new_tag('script',type='application/ld+json',id=CONTENT_MARKER)
        duplicate.string=doc.find('script',id=CONTENT_MARKER).string
        doc.head.append(duplicate)
        self.assertTrue(any('Visible content graph validation failed' in i for i in issues()))
