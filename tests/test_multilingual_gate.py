"""Blocking four-language browser regression; never submits contact requests."""
import argparse
import functools
import http.server
import json
import re
import threading
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

# Independently reviewed expected UI wording, not imported from the implementation.
LANGS = ['en', 'pt-BR', 'es', 'zh-CN']
ROWS = [["Find a home","Encontre um lar","Encuentre un hogar","找到您心仪的"],["you’ll love.","que você vai amar.","que le encantará.","家。"],["View Homes","Ver imóveis","Ver viviendas","查看住宅"],["Property Details","Detalhes do imóvel","Detalles de la propiedad","房源详情"],["Price on request","Preço sob consulta","Precio a consultar","价格请咨询"],["Homesite","Lote","Lote","地块"],["Browse available homes","Ver imóveis disponíveis","Ver viviendas disponibles","浏览在售住宅"],["Private Tours & Inquiries","Visitas privativas e consultas","Visitas privadas y consultas","专属看房与咨询"],["Choose a date","Escolha uma data","Elija una fecha","选择日期"],["Choose a time","Escolha um horário","Elija una hora","选择时间"],["Request My Tour by Text","Solicitar visita por SMS","Solicitar visita por mensaje de texto","通过短信预约看房"],["Return to Home Search","Voltar à busca de imóveis","Volver a buscar viviendas","返回房源搜索"],["Intelligent Home Finder","Busca inteligente de imóveis","Buscador inteligente de viviendas","智能找房"],["Saved Homes","Imóveis salvos","Viviendas guardadas","已收藏住宅"],["Compare Favorites","Comparar favoritos","Comparar favoritos","比较收藏"],["View Communities","Ver comunidades","Ver comunidades","查看社区"],["Digital Sales Presentation","Apresentação virtual de vendas","Presentación digital de ventas","线上购房介绍"],["Privacy & Cookies","Privacidade e cookies","Privacidad y cookies","隐私与 Cookie"],["Decline All","Recusar todos","Rechazar todo","全部拒绝"],["Allow All","Aceitar todos","Permitir todo","全部允许"],["Get Directions","Como chegar","Cómo llegar","获取路线"],["All-in Monthly Payment","Parcela mensal total","Pago mensual total","每月总付款"],["Community, floor plan, address or homesite","Comunidade, planta, endereço ou lote","Comunidad, plano, dirección o lote","社区、户型、地址或地块"],["Select a date first","Selecione uma data primeiro","Seleccione primero una fecha","请先选择日期"],["Select a date first. All times Eastern.","Selecione uma data primeiro. Todos os horários são do leste dos EUA.","Seleccione primero una fecha. Todos los horarios son del este de EE. UU.","请先选择日期。所有时间均为美国东部时间。"],["Close property details","Fechar detalhes do imóvel","Cerrar detalles de la propiedad","关闭房源详情"],["Contact Justin","Fale com Justin","Contactar a Justin","联系 Justin"],["4 Beds","4 quartos","4 dormitorios","4 卧室"],["3 Baths","3 banheiros","3 baños","3 浴室"],["2,366 Sq Ft","2,366 pés²","2,366 pies²","2,366 平方英尺"],["Homesite #0147","Lote #0147","Lote #0147","地块 #0147"],["Coming Soon","Em breve","Próximamente","即将推出"],["Move-in ready","Pronto para morar","Lista para habitar","可立即入住"],["Under construction","Em construção","En construcción","在建"],["Available Homes","Imóveis disponíveis","Viviendas disponibles","在售住宅"],["Still interested in Sold Out Fixture?","Ainda tem interesse em Sold Out Fixture?","¿Todavía le interesa Sold Out Fixture?","还对 Sold Out Fixture 感兴趣吗？"]]

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def fixture(page, origin):
    page.route(origin+'/__language_fixture__', lambda route: route.fulfill(
        status=200, content_type='text/html; charset=utf-8', body='<!doctype html><html lang="en"><header></header><main id="fixture"></main><script defer src="/assets/jm-language.js"></script><script defer src="/assets/jm-contact.js"></script></html>'))
    page.goto(origin+'/__language_fixture__')
    page.evaluate("""rows => {
      const host=document.querySelector('#fixture');
      for(const [i,row] of rows.entries()) {
        const p=document.createElement('p');p.id='label-'+i;p.textContent=row[0];host.append(p);
      }
      host.insertAdjacentHTML('beforeend','<select id="filter"><option value="S">Coming Soon</option></select><input id="query" placeholder="Community, floor plan, address or homesite"><article data-homesite="0147"><strong id="price">$437,490</strong><span id="plan">McCartney</span><span id="address">123 Fixture Lane</span></article><a id="sms" href="sms:+14075725398?body=Fixture%20property">Contact Justin</a>');
    }""", ROWS)
    for i in [0,1,2,3,0,2,1,3,0]:
        lang=LANGS[i]
        page.locator('#jm-language').select_option(lang)
        expect(page.locator('html')).to_have_attribute('lang',lang)
        for n,row in enumerate(ROWS):
            expect(page.locator('#label-'+str(n))).to_have_text(row[i])
        expect(page.locator('#filter')).to_have_value('S')
        expect(page.locator('#price')).to_have_text('$437,490')
        expect(page.locator('#plan')).to_have_text('McCartney')
        expect(page.locator('#address')).to_have_text('123 Fixture Lane')
        expect(page.locator('article')).to_have_attribute('data-homesite','0147')
        expect(page.locator('#query')).to_have_attribute('placeholder',ROWS[22][i])
        # Insert a listing after switching language: observer must translate new inventory.
        page.evaluate("""() => {const old=document.querySelector('#late');if(old)old.remove();const n=document.createElement('p');n.id='late';n.textContent='4 Beds';document.querySelector('#fixture').append(n)}""")
        expect(page.locator('#late')).to_have_text(next(row[i] for row in ROWS if row[0]=='4 Beds'))
        page.locator('#sms').click()
        dialog=page.locator('#jm-contact-choice')
        expect(dialog).to_be_visible()
        href=dialog.locator('a[href^="sms:"]').get_attribute('href')
        from urllib.parse import unquote
        message=unquote(href.split('body=',1)[1])
        preferred=['English','Brazilian Portuguese','Spanish','Mandarin Chinese'][i]
        assert message=='Fixture property Preferred language: '+preferred+'.', message
        dialog.locator('button').click()
    page.locator('#jm-language').select_option('zh-CN')
    page.reload()
    expect(page.locator('#jm-language')).to_have_value('zh-CN')
    expect(page.locator('html')).to_have_attribute('lang','zh-CN')
    page.unroute(origin+'/__language_fixture__')

def routes(root, mode):
    if mode=='fixture':
        return []
    if mode=='refresh':
        return ['/'+str(p.relative_to(root)) for folder in ['areas','communities'] for p in sorted((root/folder).glob('*.html'))]
    urls=[urlsplit(x.text).path for x in ET.parse(root/'sitemap.xml').findall('.//{*}loc')]
    return list(dict.fromkeys(['/']+urls+[x for x in ['/appointments/','/about/','/collections/','/compare/','/realtors/'] if (root/x.strip('/')/'index.html').exists()]))

# Only exact text nodes matching reviewed labels are checked, so proper names and
# addresses are not treated as untranslated text. Numeric status/price identities
# are compared against the English baseline, not hardcoded live inventory.
SNAPSHOT = """() => {
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  const labels=[];let n;
  while(n=walker.nextNode()) {
    if(!n.parentElement.closest('script,style,svg,#jm-language')) labels.push(n.nodeValue.trim());
  }
  return {labels, cards:[...document.querySelectorAll('article[data-homesite]')].map(x=>[x.dataset.homesite,(x.querySelector('.home-card-top strong')?.textContent||'').match(/\\$[\\d,]+/)?.[0]||''])};
}"""

def inspect_page(page, origin, path):
    response=page.goto(origin+path,wait_until='domcontentloaded')
    assert response and response.ok, path
    selector=page.locator('#jm-language')
    expect(selector).to_have_value('zh-CN')
    selector.select_option('en')
    expect(page.locator('html')).to_have_attribute('lang','en')
    baseline=page.evaluate(SNAPSHOT)
    for i in (1,2,3):
        selector.select_option(LANGS[i])
        expect(page.locator('html')).to_have_attribute('lang',LANGS[i])
        assert page.evaluate("localStorage.getItem('jm-language')")==LANGS[i],path
        snapshot=page.evaluate(SNAPSHOT)
        assert snapshot['cards']==baseline['cards'], (path,LANGS[i],'listing IDs or public prices changed')
        for row in ROWS:
            if row[0] in baseline['labels'] and row[i]!=row[0]:
                assert row[i] in snapshot['labels'], (path,LANGS[i],row[0],'missing translated label')
                assert row[0] not in snapshot['labels'], (path,LANGS[i],row[0],'English residual')
    page.reload(wait_until='domcontentloaded')
    expect(page.locator('#jm-language')).to_have_value('zh-CN')
    expect(page.locator('html')).to_have_attribute('lang','zh-CN')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',default='.')
    parser.add_argument('--mode',choices=['fixture','refresh','production'],default='fixture')
    args=parser.parse_args()
    root=Path(args.root).resolve()
    paths=routes(root,args.mode)
    if args.mode!='fixture':
        assert paths, 'No generated pages selected'
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=str(root)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)
    try:
        with sync_playwright() as p:
            for engine,viewport in [(p.chromium,{'width':1440,'height':900}),(p.webkit,{'width':390,'height':844})]:
                browser=engine.launch()
                context=browser.new_context(viewport=viewport)
                # Local site only; never contact external services or send a message.
                context.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
                page=context.new_page()
                fixture(page,origin)
                for path in paths:
                    inspect_page(page,origin,path)
                print('PASS',engine.name,args.mode,len(paths),'routes, four languages, dynamic fixtures, SMS intent, stable inventory IDs/prices')
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    main()
