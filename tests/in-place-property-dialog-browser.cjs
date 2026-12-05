const {chromium,webkit,devices}=require('playwright'),fs=require('node:fs'),assert=require('node:assert/strict');
const read=p=>fs.readFileSync(p,'utf8');
const raw=Array.from({length:12},(_,i)=>({lot:'fixture'+(i+1),cm:'fixture',pl:'Plan '+(i+1),a:(i+1)+' Test Street',s:'M',p:300000+i*1000,bd:4,ba:2,sq:2000,g:2,collection_url:'/fixture',ownership:{source:'/fixture',tax:1,hoa:100,hoa_monthly:true,assessment:120,assessment_monthly:false}}));
const feed={D:{h:raw,c:[{id:'fixture',n:'Fixture Community',city:'Clermont'}]},HIMG:{},PH:[],PLANPH:{},IMG:{}};
const finder=raw.map(h=>({lot:h.lot,plan:h.pl,community:'Fixture Community',community_id:h.cm,city:'Clermont',address:h.a,price:h.p,beds:h.bd,baths:h.ba,sqft:h.sq,availability:'Move-in ready'}));
const fresh={verified_at:new Date().toISOString(),verification_status:'complete',held_removals:[]};
const headingReference=read('homepage-v2-preview.html').split('<body>',1)[0].replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'')+'<body><section class="section" id="homes"><div class="section-head"><h2>Available Homes</h2></div></section><section class="section" id="communities"><div class="section-head"><h2>Communities</h2></div></section></body></html>';
const finderPage='<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/assets/property-details.css"><script defer src="/assets/ownership-details.js"></script><script defer src="/assets/in-place-property-dialog.js"></script></head><body>'+read('home-finder-body.html')+'<script defer src="/home-finder-engine.js"></script><script defer src="/home-finder.js"></script></body></html>';
(async()=>{for(const [engine,options] of [[chromium,{viewport:{width:1280,height:800}}],[webkit,devices['iPhone 13']]]){
 const browser=await engine.launch();try{
 const page=await browser.newPage(options);const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>localStorage.setItem('jm-favorites-v1',JSON.stringify(['fixture1','fixture2','fixture3','fixture4','fixture5','fixture6','removedfixture'])));
 await page.route('https://dialog.test/**',async route=>{
 const path=new URL(route.request().url()).pathname;
 if(path==='/heading-reference/')return route.fulfill({contentType:'text/html',body:headingReference});
 if(path==='/')return route.fulfill({status:500,body:'Unexpected homepage navigation'});
 if(path==='/home-finder/')return route.fulfill({contentType:'text/html',body:finderPage});
 if(path==='/compare/'||path==='/collections/')return route.fulfill({contentType:'text/html',body:read(path.slice(1)+'index.html')});
 if(path==='/data/verified-homepage.json')return route.fulfill({json:feed});
 if(path==='/data/inventory-freshness.json')return route.fulfill({json:fresh});
 if(path==='/home-finder/inventory.json')return route.fulfill({json:finder});
 if(path==='/data/floorplans.json')return route.fulfill({json:{lots:{},models:{}}});
 if((path.startsWith('/assets/')||path.startsWith('/home-finder'))&&fs.existsSync('.'+path)&&fs.statSync('.'+path).isFile())return route.fulfill({contentType:path.endsWith('.css')?'text/css':'application/javascript',body:read('.'+path)});
 return route.fulfill({status:200,body:''});
 });
 const typography=e=>{const s=getComputedStyle(e);return [s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.letterSpacing]};
 await page.goto('https://dialog.test/heading-reference/');
 const headingStyle=await page.locator('#homes h2').evaluate(typography);
 assert.deepEqual(await page.locator('#communities h2').evaluate(typography),headingStyle);
 for(const path of ['/home-finder/','/compare/?home=fixture1&home=fixture2&home=fixture3','/collections/']){
 await page.goto('https://dialog.test'+path);
 if(path.startsWith('/home-finder')){await page.locator('#finder-form button[type=submit]:enabled').waitFor();await page.locator('#finder-query').fill('4 bedrooms');await page.locator('#finder-form button[type=submit]').click();await page.locator('#hf-more').click()}
 if(path.startsWith('/compare')){await page.locator('#results .compare-details').nth(2).waitFor();await page.locator('#finance summary').click();await page.locator('#finance-fields label').filter({hasText:'Interest Rate'}).locator('input').fill('4.99')}
 const link=page.locator('a[data-jm-property]').last();await link.scrollIntoViewIfNeeded();await page.waitForTimeout(250);
 const before=await page.evaluate(()=>({url:location.href,y:scrollY,x:document.querySelector('#results.scroll')?.scrollLeft||0,history:history.length}));
 const lot=await link.getAttribute('data-jm-property');const expected=raw.find(h=>h.lot===lot);
 if(path.startsWith('/collections')){assert.ok(await link.evaluate(e=>getComputedStyle(e).backgroundColor!=='rgba(0, 0, 0, 0)'&&e.getBoundingClientRect().height>=44))}
 await link.click();await page.locator('#detail[open] #detailbody h2').waitFor();
 assert.equal(await page.locator('#detailbody h2').innerText(),expected.pl);
 assert.match(await page.locator('#detailbody .detail-price').innerText(),new RegExp(expected.p.toLocaleString('en-US')));
 assert.equal(await page.locator('#detailbody a[href^="/appointments/"]').getAttribute('href'),'/appointments/?home='+lot);
 assert.equal(await page.locator('#detailbody .share-property').count(),1);
 assert.equal(await page.locator('#detailbody a[href^="/compare/"]').count(),1);
 assert.equal(await page.evaluate(()=>location.href),before.url);
 assert.equal(await page.evaluate(()=>history.length),before.history);
 await page.locator('#detail #close').click();await page.locator('#detail').waitFor({state:'detached'});
 await page.waitForTimeout(200);
 const after=await page.evaluate(()=>({url:location.href,y:scrollY,x:document.querySelector('#results.scroll')?.scrollLeft||0,history:history.length}));
 assert.equal(after.url,before.url);assert.equal(after.history,before.history);assert.ok(Math.abs(after.y-before.y)<=3,JSON.stringify({before,after}));assert.ok(Math.abs(after.x-before.x)<=3);
 assert.equal(await link.evaluate(e=>document.activeElement===e),true);
 if(path.startsWith('/home-finder'))assert.equal(await page.locator('.hf-card').count(),12);
 if(path.startsWith('/compare'))assert.equal(await page.locator('#finance-fields label').filter({hasText:'Interest Rate'}).locator('input').inputValue(),'4.99');
 if(path.startsWith('/collections')){
 assert.equal(await page.locator('.favorite-list-card').count(),6);
 assert.deepEqual(await page.locator('#favorites-title').evaluate(typography),headingStyle);
 assert.equal(await page.locator('#status span').first().innerText(),'7 saved homes');
 assert.equal(await page.locator('.favorites-availability').innerText(),'1 saved home is no longer in current inventory. Contact Justin for alternatives.');
 const heading=await page.locator('#favorites-title').boundingBox(),status=await page.locator('#status').boundingBox();
 assert.ok(status.y>=heading.y+heading.height&&Math.abs(status.x-heading.x)<=2,JSON.stringify({heading,status}));
 assert.ok(await page.locator('#favorites-title').evaluate(e=>{const s=getComputedStyle(e);return e.getBoundingClientRect().height<=parseFloat(s.lineHeight)+2}));
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
 }
 await link.click();await page.locator('#detail[open]').waitFor();await page.keyboard.press('Escape');await page.locator('#detail').waitFor({state:'detached'});
 console.log(engine.name(),path,'in-place details, unchanged URL, scroll, focus and selections passed');
 }
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
}})().catch(e=>{console.error(e);process.exitCode=1});
