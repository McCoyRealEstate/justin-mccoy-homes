import { chromium, webkit, devices } from 'playwright';
import assert from 'node:assert/strict';
for (const [engine,options] of [[chromium,{viewport:{width:1440,height:900}}],[webkit,devices['iPhone 13']]]) {
 const browser=await engine.launch();
 try {
 const page=await browser.newPage(options);
 // Delay the verified feed to reproduce the initial desktop layout shift.
 let releaseFeed;const gate=new Promise(resolve=>{releaseFeed=resolve});
 const feedPattern='**/data/verified-homepage.json';
 await page.route(feedPattern,async route=>{await gate;await route.continue()});
 try{
  await page.goto('http://localhost:8765/',{waitUntil:'domcontentloaded'});
  await page.locator('#results[data-inventory-pending]').waitFor({state:'attached'});
  assert.equal(await page.locator('#results .home').count(),0,'Do not show unverified placeholder homes');
  if(engine.name()==='chromium')assert.ok(await page.locator('#about').evaluate(e=>e.getBoundingClientRect().top>=innerHeight),'Advisor must stay below initial desktop viewport while inventory loads');
 }finally{releaseFeed()}
 await page.locator('#results .home').first().waitFor({state:'visible'});
 assert.equal(await page.locator('#results[data-inventory-pending]').count(),0,'Remove initial reservation after load');
 await page.unroute(feedPattern);
 const background=await page.locator('.hero').evaluate(e=>getComputedStyle(e).backgroundColor);
 for(const [route,heading,link] of [['communities','Explore Our Communities','/communities/villa-mar.html'],['areas','Explore Central Florida','/areas/winter-haven.html']]){
 await page.goto('http://localhost:8765/'+route+'/');
 assert.equal(await page.locator('h1').innerText(),heading);
 assert.equal(await page.title(),route==='communities'?'Lennar Communities Near Orlando | Justin McCoy':'New Homes by City Near Orlando | Justin McCoy');
 assert.equal(await page.locator('.hero').evaluate(e=>getComputedStyle(e).backgroundColor),background);
 assert.ok(await page.locator('main a[href="'+link+'"]').count());
 const buttons=await page.locator('main > .wrap > div.city-links a').allTextContents();
 assert.deepEqual(buttons,[route==='communities'?'Browse by City →':'All Communities →','Search All Homes →']);
 // Exercise the shared timestamp guard even if a cached build still loads the script.
 await page.addScriptTag({url:'http://localhost:8765/assets/inventory-freshness.js'});
 if(route==='communities')await page.locator('main [role=status]').filter({hasText:/Last (?:updated|checked)/}).waitFor();
 else assert.equal(await page.locator('main [role=status]').count(),0,'Areas directory must not display a timestamp');

 if(route==='areas'){
 const county=page.locator('#regional-city-guide');
 assert.equal(await county.locator('.section-head .kicker').innerText(),'CENTRAL FLORIDA');
 assert.equal(await county.locator('.section-head h2').innerText(),'Counties');
 const styles=await page.evaluate(()=>{
  const read=(selector,props)=>{const el=document.querySelector(selector),cs=getComputedStyle(el);return Object.fromEntries(props.map(p=>[p,cs[p]]))};
  const heading=['fontFamily','fontSize','fontWeight','color','lineHeight','marginTop','marginBottom'];
  const button=['fontFamily','fontSize','fontWeight','lineHeight','color','backgroundColor','borderTopColor','borderTopWidth','borderTopLeftRadius','paddingTop','paddingLeft'];
  const grid=['gridTemplateColumns','columnGap','rowGap','marginTop'];
  return {headings:[read('main .section-head h2',heading),read('#regional-city-guide .section-head h2',heading)],buttons:[read('main nav.city-links > a',button),read('#regional-city-guide .county-choice > summary',button)],grids:[read('main nav.city-links',grid),read('#regional-city-guide .county-grid',grid)]}
 });
 assert.deepEqual(styles.headings[0],styles.headings[1],'County heading must match city heading');
 assert.deepEqual(styles.buttons[0],styles.buttons[1],'County button must match city button');
 assert.equal(styles.grids[0].columnGap,styles.grids[1].columnGap);
 assert.equal(styles.grids[0].rowGap,styles.grids[1].rowGap);
 assert.equal(styles.grids[0].marginTop,styles.grids[1].marginTop);
 if(engine.name()==='webkit')assert.equal(styles.grids[0].gridTemplateColumns,styles.grids[1].gridTemplateColumns);
 const lake=county.locator('details').filter({has:page.locator('summary',{hasText:'Lake County'})});
 assert.equal(await lake.count(),1);
 assert.equal(await lake.getAttribute('open'),null);
 assert.equal(await lake.locator('a[href="/areas/groveland.html"]').isVisible(),false);
 await lake.locator('summary').click();
 assert.equal(await lake.locator('a[href="/areas/groveland.html"]').isVisible(),true);
 await lake.locator('summary').click();
 assert.equal(await lake.getAttribute('open'),null);
 for(const [locale,heading] of [['pt-BR','Explore a Flórida Central'],['es','Explore Florida Central'],['zh-CN','探索佛罗里达州中部'],['en','Explore Central Florida']]){
  await page.locator('#jm-language').selectOption(locale);
  await page.waitForFunction(h=>document.querySelector('h1')?.textContent.trim()===h,heading);
 }
 }
 if(route==='communities'){
 const cards=page.locator('#community-results .community-item');
 assert.ok(await cards.count());
 const namedLinks=cards.locator('h3 a.community-name-link');
 assert.equal(await namedLinks.count(),await cards.count());
 assert.ok(await namedLinks.first().evaluate(e=>{const cs=getComputedStyle(e),heading=getComputedStyle(e.parentElement);return e.href===e.closest('.community-info').querySelector(':scope > a').href&&cs.fontSize===heading.fontSize&&cs.color===heading.color&&cs.padding==='0px'&&cs.borderTopWidth==='0px'}));
 const photos=cards.locator('img');
 assert.equal(await photos.count(),await cards.count());
 assert.equal(await photos.first().getAttribute('loading'),'eager');
 assert.equal(await photos.first().getAttribute('fetchpriority'),'high');
 const sources=await photos.evaluateAll(nodes=>nodes.map(n=>({src:n.getAttribute('src'),loading:n.loading,alt:n.alt})));
 assert.ok(sources.every((p,i)=>p.src.startsWith('/assets/directory-media/')&&p.alt&&(i===0?p.loading==='eager':p.loading==='lazy')));
 assert.ok(await page.request.get(new URL(sources[0].src,page.url()).href).then(r=>r.ok()));

 await photos.first().scrollIntoViewIfNeeded();
 await photos.first().evaluate(img=>img.decode());
 assert.ok(await photos.first().evaluate(img=>img.naturalWidth>0));
 assert.ok(parseFloat(await cards.first().evaluate(e=>getComputedStyle(e).borderTopLeftRadius))>3);
 }
 assert.ok(await page.locator('header.nav').count());
 assert.ok(await page.locator('footer.footer').count());
 assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'),'https://jus3d.com/'+route+'/');
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 }
 await page.goto('http://localhost:8765/about/');
 const browse=page.locator('#about-browse-links');
 assert.equal(await browse.count(),1);
 assert.equal(await page.locator('.about-bio h2').innerText(),'Guiding You Home');
 assert.ok(await browse.evaluate(e=>{const a=document.querySelector('.about-contact .jm-advisor-actions');return !!a && !!(a.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING) && e.closest('.about-contact')!==null}));
 assert.equal(await browse.locator('a').nth(0).innerText(),'Explore New Homes by City');
 assert.equal(await browse.locator('a').nth(1).innerText(),'Browse Lennar Communities');
 assert.equal(await browse.locator('a').nth(0).getAttribute('href'),'/areas/');
 assert.equal(await browse.locator('a').nth(1).getAttribute('href'),'/communities/');
 assert.equal(await page.locator('.about-portrait').count(),1);
 for(const link of await browse.locator('a').all()) assert.ok((await link.boundingBox()).height>=44);
 for(const [locale,heading] of [['pt-BR','Ajudando você a encontrar seu lar'],['es','Guiándote hacia tu hogar'],['zh-CN','助您找到理想家园'],['en','Guiding You Home']]){
  await page.locator('#jm-language').selectOption(locale);
  await page.waitForFunction(h=>document.querySelector('.about-bio h2')?.textContent.trim()===h,heading);
 }
 await page.goto('http://localhost:8765/communities/meadow-pointe.html');
 assert.equal(await page.title(),'Meadow Pointe | Lennar New Homes in Groveland, FL');
 const hero=page.locator('.hero.community-photo-hero');
 assert.equal(await hero.count(),1);
 const heroImage=hero.locator('img.community-hero-image');
 const heroSrc=await heroImage.getAttribute('src');
 assert.ok(heroSrc.startsWith('/assets/inventory/'));
 assert.equal(await heroImage.getAttribute('loading'),'eager');
 assert.equal(await heroImage.getAttribute('fetchpriority'),'high');
 assert.equal(await page.locator('head link[rel="preload"][as="image"][href="'+heroSrc+'"]').count(),1);
 assert.ok((await page.request.get(new URL(heroSrc,page.url()).href)).ok());
 await heroImage.evaluate(img=>img.decode());
 assert.ok(await heroImage.evaluate(img=>img.naturalWidth>0));
 const embeddedPhoto=page.locator('.home-card[data-homesite="300000"] .listing-photo img');
 assert.equal(await embeddedPhoto.getAttribute('src'),heroSrc,'Identical verified bytes should reuse a single asset');
 assert.equal(await embeddedPhoto.getAttribute('loading'),'lazy');
 const heroSizes=await hero.evaluate(e=>({title:parseFloat(getComputedStyle(e.querySelector('h1')).fontSize),eyebrow:parseFloat(getComputedStyle(e.querySelector('.eyebrow')).fontSize),city:parseFloat(getComputedStyle(e.querySelector('.community-location')).fontSize),expected:Math.max(30,Math.min(innerWidth*.045,48)),fits:e.querySelector('h1').scrollWidth<=e.clientWidth}));
 assert.ok(Math.abs(heroSizes.title-heroSizes.expected)<0.1,JSON.stringify(heroSizes));
 assert.equal(heroSizes.eyebrow,10);
 assert.equal(heroSizes.city,13);
 assert.ok(heroSizes.fits);
 const cards=page.locator('.home-card[data-homesite]');
 assert.ok(await cards.count()>1);
 assert.equal(await page.locator('.home-card button.community-save-home[data-save]').count(),await cards.count());
 const heart=page.locator('.home-card[data-homesite="300000"] .community-save-home');
 await heart.waitFor({state:'visible'});
 assert.equal(await heart.getAttribute('data-save'),'300000');
 assert.equal(await heart.getAttribute('aria-pressed'),'false');
 assert.ok(await heart.evaluate(e=>{const card=e.closest('.home-card'),photo=card.querySelector('.listing-photo'),h=e.getBoundingClientRect(),p=photo.getBoundingClientRect();return h.top>=p.top&&h.right<=p.right&&h.bottom<=p.bottom&&h.width>=40}));
 await heart.click();
 assert.equal(await heart.getAttribute('aria-pressed'),'true');
 assert.equal(await page.locator('#community-property-detail[open]').count(),0);
 assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('jm-favorites-v1'))),['300000']);
 await page.locator('#jm-language').selectOption('es');
 await page.waitForFunction(()=>document.querySelector('.community-save-home[data-save="300000"]')?.getAttribute('aria-label')==='Quitar de favoritos');
 await page.locator('#jm-language').selectOption('en');
 await page.reload();
 await page.waitForFunction(()=>document.querySelector('.community-save-home[data-save="300000"]')?.getAttribute('aria-pressed')==='true');
 await page.goto('http://localhost:8765/');
 await page.waitForFunction(()=>document.querySelector('#results .home'));
 assert.equal(await page.locator('#communities').isVisible(),false);
 assert.equal(await page.locator('#community-results a[data-community]').count(),0,'Hidden grid should not eagerly build dynamic cards');
 await page.locator('#browse-communities').click();
 await page.locator('#community-results a[data-community]').first().waitFor({state:'visible'});
 assert.ok(await page.locator('#community-results a[data-community]').count());
 await page.locator('#browse-homes').click();
 await page.locator('#results .home').first().waitFor({state:'visible'});
 await page.locator('#favorites-toggle').waitFor();
 await page.waitForFunction(()=>document.querySelector('#favorites-toggle')?.textContent.includes('(1)'));
 await page.locator('#favorites-toggle').click();
 await page.locator('#results .save-home[aria-pressed="true"]').waitFor();
 assert.equal(await page.locator('#results .home').count(),1);
 await page.locator('#results .save-home[aria-pressed="true"]').click();
 assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('jm-favorites-v1'))),[]);
 await page.goto('http://localhost:8765/communities/meadow-pointe.html');
 await page.waitForFunction(()=>document.querySelector('.community-save-home[data-save="300000"]')?.getAttribute('aria-pressed')==='false');
 await heart.click();
 await heart.click();
 assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('jm-favorites-v1'))),[]);
 const more=page.locator('.community-more-homes');
 await more.waitFor({state:'visible'});
 const batch=await page.evaluate(()=>matchMedia('(max-width:700px)').matches?10:15);
 const total=await cards.count();
 const visibleCards=page.locator('.home-card[data-homesite]:visible');
 assert.equal(await visibleCards.count(),Math.min(batch,total));
 assert.equal(await more.evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(216, 179, 114)');
 assert.equal(await more.evaluate(e=>getComputedStyle(e).color),'rgb(6, 21, 38)');
 assert.equal(await more.innerText(),'Show More Homes ('+Math.min(batch,total-batch)+' more)');
 await more.click();
 assert.equal(await visibleCards.count(),Math.min(batch*2,total));
 while(await more.isVisible()) await more.click();
 assert.equal(await visibleCards.count(),total);
 assert.equal(await more.isVisible(),false);
 await page.reload();
 await more.waitFor({state:'visible'});
 assert.equal(await visibleCards.count(),Math.min(batch,total));
 const activeContext=page.locator('#community-buyer-context');
 assert.equal(await activeContext.locator('h2').count(),0);
 assert.match(await activeContext.locator('p.sub').first().innerText(),/Explore new construction homes at Meadow Pointe/);
 assert.equal(await activeContext.locator('nav a').count(),0);
 const activeActions=page.locator('#community-guide-actions');
 assert.equal(await activeActions.count(),1);
 assert.deepEqual(await activeActions.locator('nav a').allTextContents(),['Browse all Homes in Groveland','Meet your New Home Consultant']);
 assert.equal(await activeActions.locator('nav a').first().getAttribute('href'),'/areas/groveland.html');
 const peers=page.locator('#other-communities');
 assert.equal(await peers.count(),1);
 assert.equal(await peers.locator('h2').innerText(),'Other Communities in Groveland');
 assert.ok(await peers.evaluate(e=>e.previousElementSibling?.matches('main.inventory-first') && !!e.previousElementSibling.querySelector('#available-homes .home-grid')));
 assert.ok(await peers.evaluate(e=>e.nextElementSibling?.matches('#community-guide-actions')&&e.nextElementSibling.nextElementSibling?.matches('section.advisor,section.jm-advisor')));
 assert.ok(await peers.locator('a[href="/communities/hidden-ridge.html"]').count());
 assert.equal(await peers.locator('a[href="/communities/meadow-pointe.html"]').count(),0);
 await page.goto('http://localhost:8765/communities/sold-out-fixture.html');
 assert.match(await page.locator('h1').innerText(),/Still interested/i);
 const overview=page.locator('#community-buyer-context');
 assert.equal(await overview.count(),1);
 assert.equal(await overview.locator('h2').count(),0);
 assert.match(await overview.locator('p.sub').first().innerText(),/Looking for alternatives/);
 assert.equal(await overview.locator('p.sub').count(),2);
 assert.equal(await overview.locator('nav a').count(),0);
 assert.ok(await overview.evaluate(e=>e.previousElementSibling?.classList.contains('hero')));
 assert.ok(await overview.evaluate(e=>e.nextElementSibling?.matches('main')));
 const retiredActions=page.locator('#community-guide-actions');
 assert.equal(await retiredActions.count(),1);
 assert.equal(await retiredActions.locator('nav a').count(),2);
 assert.ok(await retiredActions.evaluate(e=>{const results=document.querySelector('main .results');return !!results&&!!(results.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING)}));
 for(const link of await retiredActions.locator('nav a').all()){
  assert.ok((await link.boundingBox()).height>=44);
  assert.equal(await link.evaluate(e=>getComputedStyle(e).borderTopStyle),'solid');
 }
 for(const [locale,prefix] of [['pt-BR','Busca alternativas a '],['es','¿Busca alternativas a '],['zh-CN','正在寻找佛罗里达州 '],['en','Looking for alternatives to ']]){
  await page.locator('#jm-language').selectOption(locale);
  await page.waitForFunction(p=>document.querySelector('#community-buyer-context p.sub')?.textContent.trim().startsWith(p),prefix);
  assert.equal(await overview.locator('h2').count(),0);
  assert.equal(await overview.locator('nav a').count(),0);
  assert.equal(await retiredActions.locator('nav a').count(),2);
 }

 assert.equal(await page.getByText('Last updated',{exact:false}).count(),0);
 assert.equal(await page.getByRole('heading',{name:/Other Communities in/}).count(),0);
 assert.equal(await page.getByRole('heading',{name:'Explore Nearby Communities'}).count(),1);
 assert.ok(await page.locator('.retired-monument').count());
 assert.ok(await page.locator('.results .home img').count());
 assert.ok(await page.locator('nav[aria-label="New homes by city"]').count());
 } finally {await browser.close();}
}
