"""Browser regression for buyer-facing polish, using isolated synthetic inventory."""
import argparse
import functools
import http.server
import json
import threading
from pathlib import Path
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright, expect

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def check(browser,root,origin,production,viewport):
    ctx=browser.new_context(viewport=viewport)
    page=ctx.new_page()
    raw=[]
    for i in range(100):
        raw.append({'lot':'fixture'+str(i),'cm':'fixture','pl':'Fixture '+str(i),'a':str(i)+' Test Lane','p':400000+i*1000,'bd':4,'ba':3,'sq':2366,'s':'M' if i<76 else 'U','collection_url':'https://example.test/collection','ownership':{'source':'https://example.test/collection','collection':'Coastline Collection','tax':1,'hoa':88,'hoa_monthly':True,'assessment':2775.48,'assessment_monthly':False}})
    raw[1]['ownership']['assessment']=231.29
    raw[1]['ownership']['assessment_monthly']=True
    raw[2]['ownership'].pop('assessment_monthly')
    feed={'D':{'c':[{'id':'fixture','n':'Fixture Community','city':'St. Cloud'}],'h':raw},'IMG':{},'PH':[],'PLANPH':{},'HIMG':{},'LU':{}}
    homes=[{'lot':h['lot'],'plan':h['pl'],'city':'St. Cloud','community':'Fixture Community','community_id':'fixture','price':h['p'],'beds':4,'baths':3,'sqft':2366,'availability':'Move-in ready' if h['s']=='M' else 'Under construction'} for h in raw]
    fresh={'verified_at':datetime.now(timezone.utc).isoformat(),'verification_status':'complete','held_removals':[]}
    def intercept(route):
        from urllib.parse import urlsplit
        u=urlsplit(route.request.url)
        if not route.request.url.startswith(origin+'/'): return route.abort()
        if u.path=='/data/verified-homepage.json': return route.fulfill(json=feed)
        if u.path=='/data/inventory-freshness.json': return route.fulfill(json=fresh)
        if u.path=='/data/inventory.json': return route.fulfill(json={'listings':[]})
        if u.path=='/home-finder/inventory.json': return route.fulfill(json=homes)
        if u.path=='/data/floorplans.json': return route.fulfill(json={'lots':{h['lot']:{'tour':'https://my.matterport.com/show/?m=fixture',**({'tour_source':'owner_approved_meadow_pointe_model_tour'} if h['lot']=='fixture1' else {})} for h in raw},'models':{}})
        if u.path=='/home-finder/' and not production:
            return route.fulfill(content_type='text/html; charset=utf-8',body='<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body><header></header>'+(root/'home-finder-body.html').read_text()+'<script src="/assets/jm-language.js"></script><script src="/home-finder-engine.js"></script><script src="/home-finder.js"></script></body></html>')
        if u.path=='/' and not production:
            return route.fulfill(content_type='text/html; charset=utf-8',body=(root/'homepage-v2-preview.html').read_text())
        if u.path=='/__freshness_fixture__':
            return route.fulfill(content_type='text/html',body='<main class="inventory-section"><h2>Available Homes</h2><p id="inventory-count">1 home</p><article class="home-card" data-homesite="fixture0"><span class="home-status">Move-in ready</span></article></main><script src="/assets/inventory-freshness.js"></script>')
        return route.continue_()
    ctx.route('**/*',intercept)
    page.goto(origin+'/__freshness_fixture__')
    expect(page.locator('[role=status]')).to_contain_text('Last updated')
    assert 'Confirm current pricing and availability' not in page.locator('body').inner_text()
    fresh['verification_status']='partial'
    fresh['held_removals']=[{'lot':'fixture0'}]
    page.reload()
    expect(page.locator('[role=status]')).to_contain_text('Last checked')
    expect(page.locator('.home-status')).to_have_text('Confirm availability')
    assert 'Confirm current pricing and availability' not in page.locator('body').inner_text()
    fresh['verification_status']='complete'
    fresh['held_removals']=[]
    page.goto(origin+'/home-finder/')
    # A production cookie prompt can obscure controls; consent is local to this fixture.
    decline=page.get_by_role('button',name='Decline All',exact=True)
    if decline.count() and decline.first.is_visible(): decline.first.click()
    page.locator('#finder-query').fill('4 bedrooms under $450k')
    page.locator('#finder-form button[type=submit]:enabled').click()
    links=page.locator('#finder-results a[data-finder-lot]')
    more=page.locator('#hf-more')
    shown=page.locator('#hf-shown')
    expect(links).to_have_count(10)
    expect(shown).to_have_text('Showing 10 of 51 matching homes')
    first_ids=links.evaluate_all('(links)=>links.map(a=>a.dataset.finderLot)')
    more.click()
    expect(links).to_have_count(20)
    assert links.evaluate_all('(links)=>links.map(a=>a.dataset.finderLot)')[:10]==first_ids
    ids=links.evaluate_all('(links)=>links.map(a=>a.dataset.finderLot)')
    for i in (0,1,2,12):
        links.nth(i).click()
        dialog=page.locator('#detail')
        expect(dialog).to_be_visible(timeout=20000)
        expect(dialog.locator('h2').first).to_have_text('Fixture '+str(i))
        share=dialog.locator('.share-property')
        compare=dialog.locator('a[href^="/compare/?home="]')
        expect(share).to_have_text('Share Home')
        expect(compare).to_have_text('Compare Home')
        expect(compare).to_have_attribute('href','/compare/?home=fixture'+str(i))
        for action,border in [(share,'rgb(16, 38, 62)'),(compare,'rgb(180, 147, 82)')]:
            expect(action).to_be_visible()
            assert action.evaluate("el=>getComputedStyle(el).borderTopColor")==border
            assert action.evaluate("el=>getComputedStyle(el).borderTopStyle")=='solid'
            assert action.bounding_box()['height']>=44
        tour=dialog.locator('.property-tour-launch')
        expect(tour).to_be_visible()
        expect(tour).to_have_attribute('target','_blank')
        expect(tour).to_have_attribute('rel','noopener noreferrer')
        if i==1: expect(dialog.locator('.property-tour-note')).to_contain_text('Waterlin')
        else: expect(dialog.locator('.property-tour-note')).to_have_count(0)
        fee=dialog.locator('summary').filter(has_text='HOA & CDD Fees')
        fee.click()
        expect(dialog.get_by_text('HOA (monthly)',exact=True)).to_be_visible()
        if i!=2:
            expect(dialog.get_by_text('CDD (monthly)' if i==1 else 'CDD (monthly equivalent)',exact=True)).to_be_visible()
            expect(dialog.get_by_text('$319.29',exact=True)).to_be_visible()
            assert '$2,775.48' not in dialog.inner_text()
            assert 'CDD (annual)' not in dialog.inner_text()
        else:
            expect(dialog.locator('.ownership-fee-row').get_by_text('CDD',exact=True)).to_be_visible()
            expect(dialog.locator('.ownership-fee-row').filter(has_text='CDD')).to_contain_text('Contact Justin to confirm')
            expect(dialog.get_by_text('Total estimated monthly HOA & CDD',exact=True)).to_have_count(0)
        if i==1: page.keyboard.press('Escape')
        else: page.locator('#close').click()
        page.wait_for_url('**/home-finder/**')
        expect(page.locator('#finder-query')).to_have_value('4 bedrooms under $450k')
        expect(links).to_have_count(20)
        expect(shown).to_have_text('Showing 20 of 51 matching homes')
        assert links.evaluate_all('(links)=>links.map(a=>a.dataset.finderLot)')==ids
    page.locator('#finder-query').fill('I want to move in now.')
    page.locator('#finder-form button[type=submit]').click()
    expect(links).to_have_count(10)
    expect(shown).to_have_text('Showing 10 of 76 matching homes')
    more.click()
    expect(links).to_have_count(20)
    for locale,button,summary in [('pt-BR','Ver mais imóveis','Exibindo 20 de 76 imóveis compatíveis'),('es','Ver más viviendas','Mostrando 20 de 76 viviendas compatibles'),('zh-CN','查看更多住宅','已显示 20 / 76 套匹配住宅'),('en','Show More Homes','Showing 20 of 76 matching homes')]:
        page.locator('#jm-language').select_option(locale)
        expect(more).to_have_text(button)
        expect(shown).to_have_text(summary)
        expect(links).to_have_count(20)
    # Editing but not submitting a query must not change the loaded recommendations.
    page.locator('#finder-query').fill('unsubmitted draft')
    for n in (30,40,50,60,70,76):
        more.click()
        expect(links).to_have_count(n)
        expect(shown).to_have_text('Showing '+str(n)+' of 76 matching homes')
    assert links.evaluate_all('(links)=>links.map(a=>a.dataset.finderLot)')==['fixture'+str(i) for i in range(76)]
    expect(more).to_be_hidden()
    page.locator('#finder-query').fill('4 bedrooms under $405k')
    page.locator('#finder-form button[type=submit]').click()
    expect(links).to_have_count(6)
    expect(more).to_be_hidden()
    page.locator('#hf-reset').click()
    expect(links).to_have_count(0)
    expect(shown).to_be_empty()
    expect(more).to_be_hidden()
    if production:
        # Guard page-specific search snippets on the exact generated build.
        from html.parser import HTMLParser
        class Metadata(HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags={}
            def handle_starttag(self,tag,attrs):
                if tag=='meta':
                    a=dict(attrs)
                    key=a.get('name') or a.get('property')
                    if key in ('description','og:description','twitter:description'):
                        self.tags.setdefault(key,[]).append(a.get('content',''))
        expected={'index.html':"Explore Lennar new homes in Orlando and Central Florida with Justin McCoy, New Home Consultant. Compare communities, floor plans and arrange a tour.",'about/index.html':'Meet Justin McCoy, a Lennar New Home Consultant in Orlando. Get help comparing Central Florida new homes, floor plans and arranging private tours.',"areas/groveland.html":"Explore Lennar new construction homes in Groveland, FL. Compare Lake County communities, floor plans and current listings with Justin McCoy.","areas/minneola.html":"Browse Lennar new homes in Minneola, FL. Compare Lake County communities and floor plans, and arrange a private tour with Justin McCoy.","areas/haines-city.html":"Explore Lennar new construction homes in Haines City, FL. Compare Polk County communities, home designs and available listings with Justin McCoy.","areas/davenport.html":"Find Lennar new homes in Davenport, FL. Compare community locations, floor plans and property details with New Home Consultant Justin McCoy.","areas/st-cloud.html":"Explore Lennar new construction homes in St. Cloud, FL. Compare Osceola County communities, floor plans and listings with Justin McCoy.","areas/winter-haven.html":"Browse Lennar new homes in Winter Haven, FL. Compare Polk County communities and current listings, and arrange a tour with Justin McCoy."}
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from seo_copy import verified_nextgen_plans
        from city_directory import city_slug, city_label
        verified_homes=json.loads((root/'home-finder/inventory.json').read_text())
        for relative,description in expected.items():
            if relative.startswith('areas/'):
                slug=Path(relative).stem
                city_homes=[h for h in verified_homes if city_slug(h.get('city',''))==slug]
                if verified_nextgen_plans(city_homes):
                    city=city_label(city_homes[0]['city'])
                    description=f'Explore Lennar new homes in {city}, FL, including verified Next Gen® floor plans for multigenerational living. Compare communities with Justin McCoy.'
                elif any(h.get('availability')=='Move-in ready' for h in city_homes):
                    city=city_label(city_homes[0]['city'])
                    description=f'Explore Lennar new construction homes in {city}, FL, including move-in ready homes. Compare current listings and arrange a tour with Justin McCoy.'
            path=root/relative
            assert path.is_file(),path
            meta=Metadata()
            meta.feed(path.read_text())
            assert meta.tags.get('description')==[description],(path,meta.tags)
            assert meta.tags.get('og:description')==[description],(path,meta.tags)
            assert meta.tags.get('twitter:description')==[description],(path,meta.tags)
        # Sold-out communities must retain their truthful alternative-home metadata.
        for slug in ('waterlin','meadow-pointe'):
            path=root/'communities'/(slug+'.html')
            if not path.is_file(): continue
            meta=Metadata()
            meta.feed(path.read_text())
            assert len(meta.tags.get('description',[]))==1,path
            assert meta.tags.get('description')==meta.tags.get('og:description'),path
            if 'Still interested in ' not in path.read_text():
                community_homes=[h for h in verified_homes if h.get('community_id')==slug]
                name='Waterlin' if slug=='waterlin' else 'Meadow Pointe'
                if verified_nextgen_plans(community_homes):
                    city=city_label(community_homes[0]['city'])
                    assert meta.tags['description']==[f'Explore Lennar homes at {name} in {city}, FL, including Next Gen® floor plans for multigenerational living. Compare current listings.'],path
                else:
                    assert name+' by Lennar' in meta.tags['description'][0],path
            else:
                assert 'Next Gen®' not in meta.tags['description'][0],path
        # Verify every generated city section, not just the example screenshot.
        import re
        from html import unescape
        descriptions=[]
        for city_page in sorted((root/'areas').glob('*.html')):
            match=re.search(r'<section[^>]*id="city-community-seo"[^>]*>.*?</section>',city_page.read_text(),re.S)
            if not match: continue
            section_html=match.group(0)
            paragraph=re.search(r'<p class="sub city-community-intro">([^<]+)</p>',section_html)
            assert paragraph,city_page
            copy=unescape(paragraph.group(1))
            heading=re.search(r'<h2>Communities in ([^<]+)</h2>',section_html)
            assert heading,city_page
            city=unescape(heading.group(1))
            assert copy==f'Discover new construction communities in {city}, Florida. View each community below to compare homes, estimated payments and locations that suit your budget and lifestyle.',city_page
            assert len(re.findall(r'<p\b',section_html))==1,city_page
            assert all(x not in copy for x in ['Community guides include','Floor plans currently represented','Listed floor plans offer','Listed home sizes range']),city_page
            assert re.search(r'href="/communities/[^"]+\.html"',section_html),city_page
            descriptions.append(copy)
        assert len(descriptions)>=5,'Insufficient generated city coverage'
        assert len(set(descriptions))==len(descriptions),'Duplicate city descriptions'
        page.goto(origin+'/areas/st-cloud.html')
        section=page.locator('#city-community-seo')
        expect(section.locator('h2')).to_have_text('Communities in St. Cloud')
        expect(section.locator('p.sub').first).to_contain_text('Discover new construction communities in St. Cloud')
        assert 'Floor plans currently represented' not in section.inner_text()
        assert section.locator('a[href^="/communities/"]').count()>0
        page.locator('#jm-language').select_option('es')
        expect(section.locator('h2')).to_have_text('Comunidades en St. Cloud')
        expect(section.locator('p.sub').first).to_contain_text('Descubra comunidades de viviendas nuevas')
    ctx.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',default='.')
    parser.add_argument('--production',action='store_true')
    args=parser.parse_args()
    root=Path(args.root).resolve()
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)
    try:
        with sync_playwright() as p:
            for engine,viewport in [(p.chromium,{'width':1440,'height':900}),(p.webkit,{'width':390,'height':844})]:
                browser=engine.launch()
                try: check(browser,root,origin,args.production,viewport)
                finally: browser.close()
                print('PASS',engine.name,'tour note, ownership fees, inventory freshness, finder return and recommendation persistence')
    finally:
        server.shutdown()
        server.server_close()
if __name__=='__main__': main()
