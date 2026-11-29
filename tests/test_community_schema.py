import unittest
from enhance_community_schema import graph_for

class CommunitySchemaTest(unittest.TestCase):
    def test_verified_visible_homes_only(self):
        c={'id':'a','community':'Meadow Pointe','city':'Groveland'}
        h={'community_id':'a','lot':'123','availability':'Coming soon','plan':'McCartney','sqft':2366}
        graph=graph_for(c,[h,h,{**h,'lot':'456'},{**h,'lot':'789','availability':'Sold'}],'https://jus3d.com/communities/a.html',None,{'123','789'})
        nodes=graph['@graph']
        self.assertEqual(sum(n.get('@type')=='Residence' for n in nodes),1)
        self.assertEqual(next(n for n in nodes if n.get('@type')=='ItemList')['numberOfItems'],1)
        self.assertNotIn('Offer',str(graph))
        retired=graph_for(c,[h],'https://jus3d.com/communities/a.html',None,set())
        self.assertFalse(any(n.get('@type') in ('Residence','ItemList') for n in retired['@graph']))
