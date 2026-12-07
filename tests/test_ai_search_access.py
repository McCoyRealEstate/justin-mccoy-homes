import unittest
from audit_ai_search_access import policy,inspect_response,ORIGIN,SEARCH_AGENTS

class AIReadinessTests(unittest.TestCase):
    def test_public_routes(self):
        urls=[ORIGIN+'/',ORIGIN+'/about/']
        result=policy('User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml',urls)
        self.assertTrue(result['sitemap_declared'])
        self.assertFalse(result['requires_manual_review'])
        self.assertTrue(all(x['allowed']==2 for x in result['agents'].values()))
    def test_bot_specific_block_and_training_choice(self):
        result=policy('User-agent: *\nAllow: /\nUser-agent: GPTBot\nDisallow: /\nUser-agent: OAI-SearchBot\nDisallow: /about/',[ORIGIN+'/',ORIGIN+'/about/'])
        self.assertEqual(result['agents']['OAI-SearchBot']['blocked'],[ORIGIN+'/about/'])
        self.assertTrue(all(not result['agents'][x]['blocked'] for x in SEARCH_AGENTS if x!='OAI-SearchBot'))
    def test_complex_policy_needs_review(self):
        self.assertTrue(policy('User-agent: *\nDisallow: /*.html$',[ORIGIN+'/about/'])['requires_manual_review'])
    def test_static_access_and_restrictions(self):
        url=ORIGIN+'/about/'
        html='<html><head><link rel="canonical" href="'+url+'"></head><body><h1>About</h1></body></html>'
        self.assertEqual(inspect_response(url,200,html,{},'OAI-SearchBot')['flags'],[])
        for rule in ['nosnippet','max-snippet:0','noindex']:
            blocked=html.replace('</head>','<meta name="OAI-SearchBot" content="'+rule+'"></head>')
            self.assertTrue(inspect_response(url,200,blocked,{},'OAI-SearchBot')['flags'])
        self.assertTrue(inspect_response(url,403,html,{},'OAI-SearchBot')['flags'])
        self.assertTrue(inspect_response(url,200,html,{'x-robots-tag':'nosnippet'},'OAI-SearchBot')['flags'])
        self.assertFalse(inspect_response(url,200,html.replace('</head>','<meta name="GPTBot" content="noindex"></head>'),{},'OAI-SearchBot')['flags'])
