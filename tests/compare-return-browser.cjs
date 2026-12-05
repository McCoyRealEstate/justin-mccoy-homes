const {chromium,webkit,devices}=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict');
const compare=fs.readFileSync('compare/index.html','utf8');
const home=fs.readFileSync('homepage-v2-preview.html','utf8');
const closeCode=home.slice(home.indexOf('const returnParams='),home.indexOf("$('detail').addEventListener('cancel'"));
const cancelCode=home.split('\n').find(s=>s.startsWith("$('detail').addEventListener('cancel'"));
assert.ok(closeCode.includes('compareReturn')&&cancelCode);
const homes=[1,2,3].map(i=>({lot:'fixture'+i,cm:'fixture',pl:'Plan '+i,a:i+' Test Street',s:'M',p:300000+i*10000,bd:4,ba:2,sq:2000,g:2}));
(async()=>{
for(const [engine,options] of [[chromium,{viewport:{width:1280,height:800}}],[webkit,devices['iPhone 13']]]){
 const browser=await engine.launch();
 try{
  const page=await browser.newPage(options);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://compare.test/**',async route=>{
    const url=new URL(route.request().url()),path=url.pathname;
    if(path==='/compare/')return route.fulfill({contentType:'text/html',body:compare});
    if(path==='/')return route.fulfill({contentType:'text/html',body:'<!doctype html><dialog id="detail"><button id="close">X</button></dialog><script>const $=id=>document.getElementById(id);$("detail").showModal();'+closeCode+cancelCode+'</script>'});
    if(path==='/data/verified-homepage.json')return route.fulfill({json:{D:{h:homes,c:[{id:'fixture',n:'Fixture Community'}]}}});
    if(path==='/data/inventory-freshness.json')return route.fulfill({json:{verified_at:new Date().toISOString(),verification_status:'complete'}});
    if(path==='/assets/compare-selection.js')return route.fulfill({contentType:'application/javascript',body:fs.readFileSync('assets/compare-selection.js','utf8')});
    return route.fulfill({status:200,body:''});
  });
  await page.goto('https://compare.test/compare/?home=fixture1&home=fixture2');
  await page.waitForFunction(()=>document.querySelectorAll('#results .compare-details').length===2);
  const selects=page.locator('#selectors select');
  await selects.nth(2).selectOption('fixture3');
  await page.locator('#finance summary').click();
  const rate=page.locator('#finance-fields label').filter({hasText:'Interest Rate'}).locator('input');
  await rate.fill('4.99');
  const payment=page.locator('tbody tr').filter({has:page.getByRole('rowheader',{name:'Monthly Payment Estimate',exact:true})});
  const before=await payment.locator('td').allTextContents();
  const link=page.locator('.compare-details').nth(2);
  await link.scrollIntoViewIfNeeded();
  assert.equal(await link.getAttribute('href'),'/?home=fixture3&return=compare');
  assert.equal(await page.locator('.compare-property-actions .compare-action').count(),9);
  assert.deepEqual(await page.locator('#results tbody th').allTextContents(),['Community','Homesite','Price','Bedrooms','Bathrooms','Square Feet','Garage Spaces','Monthly HOA','Monthly CDD','Principal & Interest','PMI','Property Taxes','Home Insurance','Monthly Payment Estimate','Community Page']);
  assert.deepEqual(await page.locator('.compare-property-actions').first().locator('.compare-action').allTextContents(),['View Home Details','Explore Community','Floor Plans & Virtual Tours']);
  for(const action of await page.locator('.compare-property-actions .compare-action').all()){
    const size=await action.boundingBox();assert.ok(size.height>=44);
  }
  assert.equal(await page.locator('.community-link').first().getAttribute('href'),'/communities/fixture.html');
  await link.click();
  await page.waitForURL(u=>u.pathname==='/'&&u.searchParams.get('return')==='compare');
  await page.locator('#close').click();
  await page.waitForURL(u=>u.pathname==='/compare/');
  await page.waitForFunction(()=>document.querySelectorAll('#results .compare-details').length===3);
  assert.deepEqual(await selects.evaluateAll(els=>els.map(e=>e.value)),['fixture1','fixture2','fixture3']);
  assert.equal(await rate.inputValue(),'4.99');
  assert.deepEqual(await payment.locator('td').allTextContents(),before);
  assert.equal(await page.locator('#finance').getAttribute('open'),'');
  // A direct details URL has no trusted originating page and must still return to comparison.
  await page.goto('https://compare.test/?home=fixture2&return=compare');
  await page.locator('#close').click();
  await page.waitForURL(u=>u.pathname==='/compare/');
  assert.deepEqual(errors,[]);
  console.log(engine.name()+' comparison detail return and card actions passed');
 }finally{await browser.close()}
}
})().catch(e=>{console.error(e);process.exitCode=1});
