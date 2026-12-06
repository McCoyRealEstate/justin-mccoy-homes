const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const source=fs.readFileSync('assets/jm-analytics.js','utf8');
const fixture='<!doctype html><html><head><style>body{margin:0;min-height:1800px}.float{position:fixed;bottom:16px;right:16px}.float button,.float a{display:block;min-height:44px}.float [hidden]{display:none}</style></head><body><main id="inventory"></main><div class="float"><button id="connect-toggle" aria-expanded="false">Connect</button><div id="connect-options" hidden><a href="/appointments/">Schedule a Tour</a></div></div><footer><p>Test footer</p></footer><script>document.getElementById("connect-toggle").onclick=()=>{const p=document.getElementById("connect-options"),b=document.getElementById("connect-toggle");p.hidden=!p.hidden;b.setAttribute("aria-expanded",String(!p.hidden));};</script></body></html>';
(async()=>{
for(const engine of [chromium,webkit]){
 const browser=await engine.launch();
 try{
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[],requests=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',route=>{
    const u=new URL(route.request().url());
    if(u.hostname==='jus3d.com')return route.fulfill({status:200,contentType:'text/html',body:fixture});
    requests.push(u.hostname);
    return route.fulfill({status:200,contentType:'application/javascript',body:''});
  });
  await page.goto('https://jus3d.com/?utm_source=instagram&utm_medium=social&utm_campaign=inventory_updates');
  await page.addScriptTag({content:source});
  const banner=page.locator('#jm-cookie-banner');
  await banner.waitFor();
  const settle=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r)))));
  const gap=()=>page.evaluate(()=>{const p=document.querySelector('#jm-cookie-banner').getBoundingClientRect();const b=document.querySelector('#connect-toggle').getBoundingClientRect();const o=document.querySelector('#connect-options');return Math.min(b.top,o.hidden?Infinity:o.getBoundingClientRect().top)-p.bottom});
  await settle();
  assert.ok(await gap()>=11,engine.name()+' initial overlap');
  assert.equal(requests.length,0,'No tag request before consent');
  await page.evaluate(()=>{window.geometryReads=0;for(const id of ['connect-toggle','connect-options']){const e=document.getElementById(id),native=e.getBoundingClientRect.bind(e);e.getBoundingClientRect=()=>{window.geometryReads++;return native()}}});
  await page.evaluate(()=>{const root=document.querySelector('#inventory');for(let i=0;i<500;i++){const n=document.createElement('article');n.textContent='Home '+i;n.className='home';root.append(n);n.style.color='navy';n.hidden=i%2===0}});
  await settle();
  assert.equal(await page.evaluate(()=>window.geometryReads),0,'Unrelated inventory mutations must not remeasure contact geometry');
  await page.locator('#connect-toggle').evaluate(e=>e.click());
  await settle();
  assert.ok(await gap()>=11,'Expanded contact options must not overlap');
  await page.setViewportSize({width:430,height:740});await settle();
  assert.ok(await gap()>=11,'Viewport resize must preserve clearance');
  await page.evaluate(()=>{const old=document.querySelector('.float');old.replaceWith(old.cloneNode(true));});
  await settle();assert.ok(await gap()>=11,'Replaced contact widget must retain clearance');
  await banner.getByRole('button',{name:'Decline All'}).click();
  assert.equal(await banner.count(),0);
  assert.equal(await page.evaluate(()=>localStorage.getItem('jm-analytics-consent')),'no');
  assert.equal(requests.length,0);
  await page.locator('#jm-cookie-settings').click();
  assert.equal(await page.evaluate(()=>document.activeElement.textContent),'Decline All');
  await banner.getByRole('button',{name:'Allow All'}).click();
  await page.waitForFunction(()=>window.dataLayer?.length>=3);
  const queued=await page.evaluate(()=>Array.from(window.dataLayer,x=>Array.from(x)));
  assert.equal(queued.filter(x=>x[0]==='event'&&x[1]==='page_view').length,1);
  assert.equal(queued.find(x=>x[0]==='config')[2].campaign_source,'instagram');
  await page.evaluate(()=>window.jmAnalytics.track('tour_request_started'));
  assert.equal(await page.evaluate(()=>window.dataLayer.at(-1)[1]),'tour_request_started');
  await page.locator('#jm-cookie-settings').click();
  await banner.getByRole('button',{name:'Decline All'}).click();
  const count=await page.evaluate(()=>window.dataLayer.length);
  await page.evaluate(()=>window.jmAnalytics.track('email_click'));
  assert.equal(await page.evaluate(()=>window.dataLayer.length),count);
  assert.equal(await page.evaluate(()=>window['ga-disable-G-L2BF6D54DT']),true);
  assert.deepEqual(errors,[]);
  console.log('PASS',engine.name(),'privacy, consent, campaign attribution, control layout, unrelated DOM mutation isolation');
 }finally{await browser.close()}
}
})().catch(e=>{console.error(e);process.exitCode=1});
