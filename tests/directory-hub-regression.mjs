import { chromium, webkit, devices } from 'playwright';
import assert from 'node:assert/strict';
for (const [engine,options] of [[chromium,{viewport:{width:1440,height:900}}],[webkit,devices['iPhone 13']]]) {
 const browser=await engine.launch();
 try {
 const page=await browser.newPage(options);
 await page.goto('http://localhost:8765/');
 const background=await page.locator('.hero').evaluate(e=>getComputedStyle(e).backgroundColor);
 for(const [route,heading,link] of [['communities','Explore Our Communities','/communities/villa-mar.html'],['areas','Explore by City','/areas/winter-haven.html']]){
 await page.goto('http://localhost:8765/'+route+'/');
 assert.equal(await page.locator('h1').innerText(),heading);
 assert.equal(await page.locator('.hero').evaluate(e=>getComputedStyle(e).backgroundColor),background);
 assert.ok(await page.locator('main a[href="'+link+'"]').count());
 if(route==='communities'){
 const cards=page.locator('#community-results .community-item');
 assert.ok(await cards.count());
 const photos=cards.locator('img');
 assert.equal(await photos.count(),await cards.count());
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
 } finally {await browser.close();}
}
