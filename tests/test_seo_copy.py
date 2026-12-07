import unittest
from seo_copy import verified_nextgen_plans
import json
from bs4 import BeautifulSoup
from sitewide_seo import normalize_authority, validate_authority, PERSON_ID, WEBSITE_ID, AUTHORITY_MARKER, schema_nodes
from seo_copy import CITY_DESCRIPTIONS, COMMUNITY_DESCRIPTIONS, city_description, community_description, community_buyer_context, community_guide_actions, city_search_title, community_search_title

from sitewide_seo import visible_content_graph, normalize_visible_content, validate_visible_content, CONTENT_MARKER

class CopyTest(unittest.TestCase):
    def test_visible_content_graph(self):
        route='/areas/'
        routes=[route,'/areas/st-cloud.html','/areas/groveland.html']
        doc=BeautifulSoup('<main><nav class="city-links"><a href="/areas/st-cloud.html">St. Cloud, FL →</a><a href="/areas/groveland.html">Groveland, FL →</a></nav><a href="/">Other</a></main>','html.parser')
        head=BeautifulSoup('','html.parser')
        original=str(doc)
        normalize_visible_content(head,doc,route,routes)
        self.assertEqual(str(doc),original)
        validate_visible_content(head,doc,route,routes)
        items=visible_content_graph(doc,route,routes)['mainEntity']['itemListElement']
        self.assertEqual([x['position'] for x in items],[1,2])
        self.assertEqual(items[0]['item']['name'],'St. Cloud, FL')
        initial=str(head)
        normalize_visible_content(head,doc,route,routes)
        self.assertEqual(str(head),initial)
        doc.select_one('a')['href']='/areas/missing.html'
        with self.assertRaises(AssertionError):
            validate_visible_content(head,doc,route,routes)
        route='/communities/waterlin.html'
        doc=BeautifulSoup('<h1>Waterlin</h1><section id="community-buyer-context"><span data-seo-plan-examples>McCartney, Discovery</span><span data-seo-plan-examples>McCartney</span></section>','html.parser')
        normalize_visible_content(head,doc,route,[route])
        self.assertEqual([x['name'] for x in visible_content_graph(doc,route,[route])['mentions']],['McCartney','Discovery'])
        doc.h1.string='Still interested in Waterlin?'
        normalize_visible_content(head,doc,route,[route])
        self.assertIsNone(head.find('script',id=CONTENT_MARKER))
        validate_visible_content(head,doc,route,[route])

    def test_professional_graph_resolves_and_is_idempotent(self):
        route='/communities/'
        url='https://jus3d.com'+route
        head=BeautifulSoup('<script type="application/ld+json">'+json.dumps({'@context':'https://schema.org','@type':'CollectionPage','url':url,'publisher':{'@id':PERSON_ID},'isPartOf':{'@id':WEBSITE_ID}})+'</script>','html.parser')
        with self.assertRaises(AssertionError):
            validate_authority(head,route)
        normalize_authority(head,route)
        validate_authority(head,route)
        self.assertEqual(len(head.find_all('script',id=AUTHORITY_MARKER)),1)
        initial=str(head)
        normalize_authority(head,route)
        self.assertEqual(str(head),initial)
        head.find('script',id=AUTHORITY_MARKER).decompose()
        with self.assertRaises(AssertionError):
            validate_authority(head,route)

    def test_verified_nextgen_intent(self):
        home={'community_id':'waterlin','plan':'Mccartney','availability':'Move-in ready'}
        self.assertEqual(verified_nextgen_plans([home]),['McCartney'])
        self.assertEqual(verified_nextgen_plans([{**home,'availability':'Sold'}]),[])
        self.assertEqual(verified_nextgen_plans([{**home,'community_id':'unknown'}]),[])
        self.assertEqual(verified_nextgen_plans([{**home,'plan':'McCartney II'}]),[])
        self.assertIn('Next Gen®',city_description('st-cloud','St. Cloud',[home]))
        self.assertNotIn('Next Gen®',city_description('st-cloud','St. Cloud',[]))
        self.assertIn('Next Gen®',community_description('waterlin','Waterlin','St. Cloud',homes=[home]))
        self.assertEqual(community_description('waterlin','Waterlin','Saint Cloud',homes=[home]),community_description('waterlin','Waterlin','St. Cloud',homes=[home]))
        self.assertNotIn('Next Gen®',community_description('waterlin','Waterlin','St. Cloud',inactive=True,homes=[home]))
        self.assertNotIn('Next Gen®',community_description('westview','Westview','Kissimmee',homes=[home]))
        self.assertIn('data-nextgen-context="true"',community_buyer_context('Waterlin','St. Cloud','st-cloud',[home]))
        self.assertNotIn('data-nextgen-context',community_buyer_context('Waterlin','St. Cloud','st-cloud',[home],inactive=True))

    def test_source_grounded_mccartney_answer(self):
        from seo_copy import MCCARTNEY_GUIDE_COMMUNITIES, NEXT_GEN_SOURCES
        for community in MCCARTNEY_GUIDE_COMMUNITIES:
            home={'community_id':community,'plan':'McCartney','availability':'Move-in ready'}
            doc=BeautifulSoup(community_buyer_context('Example','Groveland','groveland',[home]),'html.parser')
            answer=doc.select_one('[data-nextgen-buyer-answer]')
            self.assertIsNotNone(answer,community)
            self.assertIn('private suite',answer.get_text())
            self.assertEqual(answer.select_one('a')['href'],NEXT_GEN_SOURCES[(community,'mccartney')])
            self.assertTrue(answer.select_one('a')['href'].endswith('/mccartney'))
            self.assertNotIn('data-nextgen-buyer-answer',community_buyer_context('Example','Groveland','groveland',[home],inactive=True))
            self.assertNotIn('data-nextgen-buyer-answer',community_buyer_context('Example','Groveland','groveland',[{**home,'availability':'Sold'}]))
            self.assertNotIn('data-nextgen-buyer-answer',community_buyer_context('Example','Groveland','groveland',[{**home,'plan':'McCartney II'}]))
            self.assertNotIn('data-nextgen-buyer-answer',community_buyer_context('Example','Groveland','groveland',[{**home,'community_id':'unknown'}]))

    def test_verified_move_in_ready_city_intent(self):
        home={'community_id':'fixture','plan':'Example','availability':'Move-in ready'}
        ready=city_description('haines-city','Haines City',(h for h in [home]))
        self.assertIn('move-in ready homes',ready)
        self.assertIn('Haines City, FL',ready)
        self.assertLessEqual(len(ready),160)
        for status in ('Coming soon','Under construction','Sold','Unknown',None):
            self.assertEqual(city_description('haines-city','Haines City',[{**home,'availability':status}]),CITY_DESCRIPTIONS['haines-city'])
        self.assertEqual(city_description('haines-city','Haines City',[]),CITY_DESCRIPTIONS['haines-city'])
        nextgen={**home,'community_id':'waterlin','plan':'McCartney'}
        self.assertIn('Next Gen®',city_description('st-cloud','St. Cloud',[nextgen,home]))
        self.assertNotIn('move-in ready homes',city_description('st-cloud','St. Cloud',[nextgen,home]))

    def test_search_intent_titles(self):
        self.assertEqual(city_search_title('Saint Cloud'),'New Construction Homes in St. Cloud, FL | Lennar')
        self.assertEqual(city_search_title('Haines City'),'New Construction Homes in Haines City, FL | Lennar')
        self.assertEqual(community_search_title('Waterlin','Saint Cloud'),'Waterlin | Lennar New Homes in St. Cloud, FL')
        self.assertEqual(community_search_title('Lennar at Esplanade','Kissimmee'),'Lennar at Esplanade | New Homes in Kissimmee, FL')
        self.assertEqual(community_search_title('Future Community','Future City'),'Future Community | Lennar New Homes in Future City, FL')

    def test_city_inventory_answer_matches_published_scope(self):
        from seo_copy import city_inventory_answer
        links=[('waterlin','Waterlin')]
        ready={'lot':'A1','city':'Saint Cloud','community_id':'waterlin','plan':'McCartney','availability':'Move-in ready'}
        soon={**ready,'lot':'A2','availability':'Coming soon'}
        unknown={**ready,'lot':'A3','availability':'Confirm availability','plan':'Unknown'}
        other={**ready,'lot':'A4','city':'Davenport'}
        unlinked={**ready,'lot':'A5','community_id':'unknown'}
        rows=[ready,soon,unknown,other,unlinked,ready]
        html=city_inventory_answer('St. Cloud',rows,links)
        doc=BeautifulSoup(html,'html.parser')
        self.assertEqual([x.get_text() for x in doc.select('strong')],['3','1','1','1'])
        self.assertIn('McCartney',doc.get_text())
        self.assertIn('Confirm availability:',doc.get_text())
        self.assertNotIn('Under construction:',doc.get_text())
        self.assertIn('Availability and construction status can change.',doc.get_text())
        self.assertEqual(city_inventory_answer('St. Cloud',[other,unlinked],links),'')
        self.assertEqual(city_inventory_answer('St. Cloud',[ready,{**ready,'availability':'Coming soon'}],links),'')
        self.assertNotIn('Next Gen®',city_inventory_answer('St. Cloud',[unknown],links))

    def test_regional_city_guide_only_links_verified_routes(self):
        from seo_copy import regional_city_guide
        cities={'groveland':'Groveland','clermont':'Clermont','st-cloud':'St. Cloud','future-city':'Future City'}
        html=regional_city_guide(cities,{'/areas/groveland.html','/areas/st-cloud.html','/areas/future-city.html'})
        doc=BeautifulSoup(html,'html.parser')
        self.assertEqual({a['href'] for a in doc.select('a[href^="/areas/"]')},{'/areas/groveland.html','/areas/st-cloud.html'})
        self.assertIn('Lake County',doc.get_text())
        self.assertIn('Osceola County',doc.get_text())
        self.assertNotIn('Polk County',doc.get_text())
        self.assertNotIn('Clermont',doc.get_text())
        self.assertNotIn('Future City',doc.get_text())
        self.assertIn('not the legal county of each property',doc.get_text())
        self.assertEqual(len(doc.select('a[href^="https://"]')),2)
        self.assertEqual(regional_city_guide(cities,set()),'')

    def test_reviewed_copy(self):
        self.assertEqual(len(CITY_DESCRIPTIONS),13)
        self.assertEqual(len(COMMUNITY_DESCRIPTIONS),26)
        for rows in (CITY_DESCRIPTIONS,COMMUNITY_DESCRIPTIONS):
            self.assertEqual(len(set(rows.values())),len(rows))
            for slug,value in rows.items():
                self.assertTrue(70<=len(value)<=160,(slug,len(value)))
    def test_future_routes_and_inactive(self):
        self.assertIn('Example City, FL',city_description('example-city','Example City'))
        self.assertIn('Example Community in Example City, FL',community_description('example','Example Community','Example City'))
        inactive=community_description('waterlin','Waterlin','St. Cloud',inactive=True)
        self.assertIn('future availability',inactive)
        self.assertNotIn('schedule a private tour',inactive)

    def test_buyer_context_truthfulness_and_links(self):
        homes=[{'plan':'McCartney','availability':'Move-in ready'},{'plan':'Unknown','availability':'Coming soon'},{'plan':'Sold Plan','availability':'Sold'},{'plan':'A & B','availability':'Coming soon'}]
        active=community_buyer_context('Fixture & Co','Saint Cloud','st-cloud',homes)
        self.assertNotIn('<h2>',active)
        self.assertIn('Review floor plans, construction status and estimated ownership costs before choosing a home to tour.',active)
        self.assertNotIn('<nav',active)
        actions=community_guide_actions('Saint Cloud','st-cloud')
        self.assertIn('Meet your New Home Consultant',actions)
        self.assertIn('Browse all Homes in St. Cloud',actions)
        self.assertIn('/areas/st-cloud.html',actions)
        self.assertIn('Browse all Homes in Haines City',community_guide_actions('Haines City','haines-city'))
        self.assertIn('Fixture &amp; Co in St. Cloud, Florida.',active)
        self.assertIn('A &amp; B, McCartney',active)
        self.assertNotIn('Sold Plan',active)
        self.assertNotIn('Unknown',active)
        retired=community_buyer_context('Fixture','Saint Cloud',None,homes,inactive=True)
        self.assertIn('Looking for alternatives',retired)
        self.assertNotIn('<h2>',retired)
        self.assertIn('Compare nearby communities and ask about future availability.',retired)
        self.assertNotIn('<nav',retired)
        self.assertNotIn('McCartney',retired)
        fallback=community_guide_actions('Saint Cloud',None)
        self.assertIn('href="/areas/"',fallback)
        self.assertIn('Browse by City',fallback)
        self.assertIn('Meet your New Home Consultant',fallback)

if __name__=='__main__': unittest.main()
