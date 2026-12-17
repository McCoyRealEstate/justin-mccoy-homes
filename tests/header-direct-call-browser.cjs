const {chromium,webkit}=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict');
const read=p=>fs.readFileSync(p,'utf8');
const workflow=read('.github/workflows/pages-v2-production.yml');
const section=workflow.slice(workflow.indexOf('css="""/* Shared public page rhythm'),workflow.indexOf("asset=root/'assets'/'page-spacing.css'"));
const css=[...section.matchAll(/css(?:\+)?="""([\s\S]*?)"""/g)].map(m=>m[1]).join('\n');
assert.ok(css.includes('a.jm-header-call')&&css.includes('jm-brand-name'));
const assets=['site-navigation.js','jm-language.js','jm-contact.js','shared-connect.js','jm-analytics.js'];
const header='<header class="nav"><div class="wrap navin"><a class="logo" href="/">Justin McCoy</a><nav><a href="tel:+14075725398">Old call</a></nav></div></header>';
const community='<header class="nav"><div class="wrap navin"><a class="brand" href="/">Justin McCoy</a><nav><a href="/">Home</a></nav></div></header>';
const legacyCommunityCss='header{padding:18px 22px;display:flex;font:16px/1.65 system-ui}header a{font-weight:800;letter-spacing:.02em}header nav{display:flex;flex-wrap:wrap;gap:20px;font-size:14px}header nav a{font-weight:600}';
const utility='<header><div class="wrap"><a class="brand" href="/">Justin McCoy</a></div></header>';
(async()=>{for(const engine of [chromium,webkit]){
 const browser=await engine.launch();
 try{for(const width of [320,360,390,430,768,1440]){
 const page=await browser.newPage({viewport:{width,height:900},isMobile:engine===webkit&&width<700,hasTouch:width<700});
 await page.addInitScript(()=>{localStorage.setItem('jm-analytics-consent','yes');window.callEvents=[];window.gtag=(...args)=>window.callEvents.push(args);window.addEventListener('click',e=>{if(e.target.closest('#jm-header-call,#connect-options a[href^="tel:"]')){window.callWasIntercepted=e.defaultPrevented;e.preventDefault()}})});
 await page.route('https://jus3d.com/**',route=>{
 const path=new URL(route.request().url()).pathname;
 const name=path.split('/').pop();
 if(assets.includes(name))return route.fulfill({contentType:'application/javascript; charset=utf-8',body:read('assets/'+name)});
 if(path==='/favicon.ico')return route.fulfill({status:204});
 return route.fulfill({contentType:'text/html; charset=utf-8',body:'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>*{box-sizing:border-box}body{margin:0} .wrap{margin:auto;width:calc(100% - 44px)}'+(path.startsWith('/communities/')?legacyCommunityCss:'')+css+'</style></head><body>'+(path==='/compare/'?utility:path.startsWith('/communities/')?community:header)+'<script data-jm-initial-nav="fixture">'+read('assets/site-navigation.js')+'</script><main><p>Page content</p></main><script>window.initialHeader={height:document.querySelector("header").getBoundingClientRect().height,mainTop:document.querySelector("main").getBoundingClientRect().top,select:document.querySelector("#jm-language"),languageCount:document.querySelectorAll("#jm-language").length,integrated:document.querySelector("header").classList.contains("jm-integrated-header")};</script>'+(path==='/'?'<div class="float"><button id="connect-toggle" onclick="document.getElementById(&quot;connect-options&quot;).hidden=!document.getElementById(&quot;connect-options&quot;).hidden">Let’s Connect</button><div id="connect-options" hidden><a href="tel:+14075725398">Legacy call</a></div></div>':'')+'<footer></footer>'+assets.filter(a=>a!=='site-navigation.js').map(a=>'<script defer src="/assets/'+a+'"></script>').join('')+'</body></html>'});
 });
 let baselineMenu;
 for(const path of ['/','/compare/','/communities/meadow-pointe.html']){
 await page.goto('https://jus3d.com'+path);
 const call=page.locator('#jm-header-call');await call.waitFor({state:'visible'});
 await page.waitForFunction(()=>document.querySelector('#jm-language')?.dataset.jmLanguageReady==='true');
 const stable=await page.evaluate(()=>{const initial=window.initialHeader;return {integrated:initial.integrated,sameControl:initial.select===document.querySelector('#jm-language'),initialCount:initial.languageCount,finalCount:document.querySelectorAll('#jm-language').length,heightDelta:Math.abs(initial.height-document.querySelector('header').getBoundingClientRect().height),mainTopDelta:Math.abs(initial.mainTop-document.querySelector('main').getBoundingClientRect().top)}});
 assert.ok(stable.integrated&&stable.sameControl&&stable.initialCount===1&&stable.finalCount===1&&stable.heightDelta<1&&stable.mainTopDelta<1,JSON.stringify({path,width,engine:engine.name(),stable}));

 assert.equal(await call.count(),1);
 assert.equal(await call.getAttribute('href'),'tel:+16893216555');
 const bounds=await call.boundingBox();assert.ok(bounds.width>=44&&bounds.height>=44);
 const overlaps=await page.evaluate(()=>{
 const rect=s=>document.querySelector(s).getBoundingClientRect();
 const brand=rect('.jm-brand'),call=rect('#jm-header-call'),lang=rect('#jm-language'),menu=rect('.jm-menu-bar');
 const text=document.createRange();text.selectNodeContents(document.querySelector('.jm-brand-subtitle'));const subtitle=text.getBoundingClientRect();
 const nameRange=document.createRange();nameRange.selectNodeContents(document.querySelector('.jm-brand-name'));const name=nameRange.getBoundingClientRect();
 return {ok:brand.right<=call.left+1&&Math.max(name.right,subtitle.right)<=call.left+1&&call.right<=lang.left+1&&lang.right<=menu.left+1&&menu.right<=innerWidth+1&&document.documentElement.scrollWidth<=innerWidth+1,brand:brand.right,call:call.left,subtitle:subtitle.right,name:name.right,menu:menu.right,viewport:innerWidth};
 });
 assert.ok(overlaps.ok,JSON.stringify({engine:engine.name(),width,path,overlaps}));
 await call.click();
 assert.equal(await page.evaluate(()=>window.callWasIntercepted),false,'Call must bypass contact options');
 assert.equal(await page.locator('#jm-contact-choice[open]').count(),0);
 assert.equal(await page.evaluate(()=>window.callEvents.filter(e=>e[0]==='event'&&e[1]==='call_click').length),1);
 for(const [lang,label] of [['pt-BR','Ligar para Justin no 689-321-6555'],['es','Llamar a Justin al 689-321-6555'],['zh-CN','致电 Justin：689-321-6555'],['en','Call Justin at 689-321-6555']]){
 await page.locator('#jm-language').selectOption(lang);
 await page.waitForFunction(({lang,label})=>document.documentElement.lang===lang&&document.querySelector('#jm-header-call').getAttribute('aria-label')===label,{lang,label},{timeout:8000}).catch(async e=>{throw new Error('Call locale mismatch '+JSON.stringify({engine:engine.name(),width,path,lang,actual:await call.getAttribute('aria-label'),documentLang:await page.locator('html').getAttribute('lang'),selected:await page.locator('#jm-language').inputValue()})+': '+e.message)});
 assert.equal(await call.getAttribute('href'),'tel:+16893216555');
 assert.equal(await page.locator('#connect-options a[href^="tel:"]').getAttribute('href'),'tel:+16893216555');
 }
 const connect=page.locator('#connect-toggle'),panel=page.locator('#connect-options');
 await connect.click();assert.equal(await panel.isVisible(),true);
 const floatingCall=panel.locator('a[href^="tel:"]');assert.equal(await floatingCall.count(),1);
 assert.equal(await floatingCall.getAttribute('href'),'tel:+16893216555');
 assert.equal(await panel.locator('a[href="/appointments/"]').count(),1);
 assert.equal(await panel.locator('a[href^="https://wa.me/14075725398?"]').count(),1);
 await page.evaluate(()=>window.callWasIntercepted=null);
 await floatingCall.click();assert.equal(await page.evaluate(()=>window.callWasIntercepted),false,'Floating call must bypass contact options');
 assert.equal(await page.locator('#jm-contact-choice[open]').count(),0);
 assert.equal(await page.evaluate(()=>window.callEvents.filter(e=>e[0]==='event'&&e[1]==='call_click').length),2);
 if(await panel.isVisible())await connect.click();
 await page.locator('.jm-menu-toggle').click();assert.equal(await page.locator('#jm-site-menu').isVisible(),true);const menuStyle=await page.evaluate(()=>{const pick=(s,props)=>{const cs=getComputedStyle(document.querySelector(s));return props.map(p=>cs[p])};return [pick('#jm-site-menu',['backgroundColor','fontFamily','fontSize','fontWeight','lineHeight','padding','borderRadius']),pick('#jm-site-menu a:nth-child(2)',['color','fontFamily','fontSize','fontWeight','letterSpacing','padding','minHeight']),pick('.jm-menu-toggle',['color','fontFamily','fontSize','fontWeight'])]});if(path==='/')baselineMenu=menuStyle;else assert.deepEqual(menuStyle,baselineMenu,'Menu typography must match homepage');await page.locator('.jm-menu-toggle').click();assert.equal(await page.locator('#jm-site-menu').isVisible(),false);
 }
 await page.close();console.log(engine.name(),width,'direct call, no overlap, analytics and languages passed');
 }}finally{await browser.close()}
}})().catch(e=>{console.error(e);process.exitCode=1});
