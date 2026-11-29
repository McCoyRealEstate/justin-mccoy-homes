import unittest
from enhance_local_schema import graphs, ORIGIN

class LocalSchemaTest(unittest.TestCase):
    def test_canonical_routes_only(self):
        feed={'communities':[{'id':'a','city':'Groveland'},{'id':'b','city':'Groveland'},{'id':'c','city':'Clermont'}]}
        city=ORIGIN+'/areas/groveland.html'
        home=ORIGIN+'/'
        community=ORIGIN+'/communities/a.html'
        result=dict(graphs(feed,{city,home,community}))
        self.assertEqual(set(result),{city,home})
        self.assertEqual(result[city][0]['containsPlace'],[{'@id':community+'#community'}])
        self.assertEqual(result[home][0]['subjectOf'],[{'@id':city+'#webpage'}])
