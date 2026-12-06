import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import notify_indexnow as n

HOME=n.ORIGIN+'/'
CITY=n.ORIGIN+'/areas/groveland.html'
NEW=n.ORIGIN+'/communities/new.html'
FEED={'D':{'h':[{'lot':'001','cm':'test','p':300000,'s':'M'}],
           'c':[{'id':'test','n':'Example'}]}}
def html(url=HOME, text='Home', stamp='Yesterday'):
    return ('<html><head><title>Example</title><meta name="description" content="Example homes">'
            '<link rel="canonical" href="'+url+'"><script type="application/ld+json">'
            '{"@type":"WebPage"}</script></head><body><h1>'+text+'</h1>'
            '<span id="inventory-checked">'+stamp+'</span>'
            '<a href="/areas/">Cities</a><script>var test=1;</script></body></html>')
def state(pages):
    return {'version':1,'commit':'example','pages':pages}

class IndexNowTests(unittest.TestCase):
    def test_diff_ignores_unchanged_and_keeps_new_updated_removed(self):
        old=state({HOME:'same',CITY:'old',n.ORIGIN+'/old/':'old'})
        new=state({HOME:'same',CITY:'new',NEW:'new'})
        self.assertEqual(n.changed(old,new),sorted([CITY,NEW,n.ORIGIN+'/old/']))
        self.assertEqual(n.changed(old,old),[])
        with self.assertRaises(ValueError):
            n.changed(old,state({}))
        with self.assertRaises(ValueError):
            n.changed(old,state({'https://other.example/':'x'}))

    def test_timestamp_only_does_not_trigger_but_content_and_inventory_do(self):
        base=n.page_fingerprint(HOME,html(),FEED)
        self.assertEqual(base,n.page_fingerprint(HOME,html(stamp='Today'),FEED))
        self.assertEqual(base,n.page_fingerprint(HOME,html().replace('var test=1','var test=2'),FEED))
        self.assertNotEqual(base,n.page_fingerprint(HOME,html(text='New price'),FEED))
        updated=json.loads(json.dumps(FEED))
        updated['D']['h'][0]['p']=310000
        self.assertNotEqual(base,n.page_fingerprint(HOME,html(),updated))
        self.assertNotEqual(n.page_fingerprint(n.ORIGIN+'/communities/',html(n.ORIGIN+'/communities/'),FEED),
                            n.page_fingerprint(n.ORIGIN+'/communities/',html(n.ORIGIN+'/communities/'),updated))
        self.assertEqual(n.page_fingerprint(CITY,html(CITY),FEED),
                         n.page_fingerprint(CITY,html(CITY),updated))

    def test_validated_snapshot_and_invalid_metadata(self):
        raw=html().encode()
        feed=json.dumps(FEED).encode()
        manifest=json.dumps({'commit':'a','files':{'index.html':hashlib.sha256(raw).hexdigest(),
                    'data/verified-homepage.json':hashlib.sha256(feed).hexdigest()}}).encode()
        data={'/':raw,'/data/build-version.json':manifest,
              '/sitemap.xml':b'<urlset><url><loc>https://jus3d.com/</loc></url></urlset>',
              '/data/verified-homepage.json':feed,
              '/data/inventory-freshness.json':b'{"verification_status":"complete","held_removals":[]}'}
        self.assertEqual(set(n.snapshot(data.__getitem__,workers=1)['pages']),{HOME})
        data['/']=html(text='Corrupted').encode()
        with self.assertRaises(ValueError):
            n.snapshot(data.__getitem__,workers=1)
        with self.assertRaises(ValueError):
            n.page_fingerprint(CITY,html(),FEED)
        with self.assertRaises(ValueError):
            n.page_fingerprint(HOME,html().replace('<title>','<meta name="robots" content="noindex"><title>'),FEED)
        with self.assertRaises(ValueError):
            n.urls_from(b'<urlset><url><loc>https://jus3d.com/?x=1</loc></url></urlset>')

    def test_no_post_if_unchanged_and_rejection_preserves_state(self):
        old=state({HOME:'old'})
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'state.json'
            def live(path):
                return n.KEY.encode() if path.endswith('.txt') else b'{"commit":"example"}'
            with patch.object(n,'fetch_live',side_effect=live),patch.object(n,'prior_state',return_value=old),patch.object(n,'snapshot',return_value=old),patch.object(n.requests,'post') as post:
                n.main(output)
                post.assert_not_called()
                self.assertEqual(json.loads(output.read_text()),old)
            new=state({HOME:'new'})
            with patch.object(n,'fetch_live',side_effect=live),patch.object(n,'prior_state',return_value=old),patch.object(n,'snapshot',return_value=new),patch.object(n.requests,'post',return_value=Mock(status_code=429)) as post:
                with self.assertRaises(RuntimeError):
                    n.main(output)
                self.assertEqual(json.loads(output.read_text()),old)
                self.assertEqual(post.call_args.kwargs['json']['urlList'],[HOME])
            with patch.object(n,'fetch_live',side_effect=live),patch.object(n,'prior_state',return_value=old),patch.object(n,'snapshot',return_value=new),patch.object(n.requests,'post',return_value=Mock(status_code=200)):
                n.main(output)
                self.assertEqual(json.loads(output.read_text()),new)

    def test_removed_url_requires_actual_live_evidence(self):
        for code in (404,410):
            with patch.object(n.requests,'get',return_value=Mock(status_code=code,headers={})):
                n.removed_verified(CITY)
        with patch.object(n.requests,'get',return_value=Mock(status_code=200,headers={},content=html(CITY).encode())):
            with self.assertRaises(ValueError):
                n.removed_verified(CITY)
        with patch.object(n.requests,'get',return_value=Mock(status_code=503,headers={})):
            with self.assertRaises(ValueError):
                n.removed_verified(CITY)
