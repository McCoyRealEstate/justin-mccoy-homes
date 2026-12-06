import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const origin = 'http://127.0.0.1:8765';
const cities = [
  ['groveland', 'Groveland', new Set(['meadow-pointe', 'hidden-ridge'])],
  ['st-cloud', 'St. Cloud', new Set(['bridgewalk', 'waterlin'])],
  ['haines-city', 'Haines City', new Set(['crosswinds'])],
  ['clermont', 'Clermont', new Set()],
  ['davenport', 'Davenport', new Set()],
  ['winter-haven', 'Winter Haven', new Set(['villa-mar'])],
];

const browser = await chromium.launch({ headless: true });
try {
  for (const viewport of [{width: 1920, height: 1080}, {width: 1440, height: 900}, {width: 1024, height: 768}, {width: 768, height: 1024}, {width: 390, height: 844}]) {
    for (const [slug, city, allowed] of cities) {
      const page = await browser.newPage({ viewport });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(origin + '/areas/' + slug + '.html', {waitUntil: 'domcontentloaded'});
      await page.waitForFunction(() => /^\d+ homes?$/.test(document.querySelector('#count')?.textContent||''), undefined, {timeout:30000});
      assert.match(await page.locator('h1').first().innerText(), new RegExp(city.replace('.', '\.'), 'i'));
      assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'), 'https://jus3d.com/areas/' + slug + '.html');
      assert.equal(await page.locator('#city').inputValue(),city);
      await page.locator('#inventory-checked').waitFor({state:'visible'});
      const intro=page.locator('#city-community-seo .city-community-intro');
      if(await page.locator('#city-community-seo').count()){
        assert.equal(await intro.innerText(),'Discover new construction communities in '+city+', Florida. View each community below to compare homes, estimated payments and locations that suit your budget and lifestyle.');
        assert.equal(await page.locator('#city-community-seo p').count(),1);
      }
      assert.equal(await page.locator('nav[aria-label="New homes by city"] a[href="/areas/"]').innerText(),'All Cities →');
      assert.equal(await page.locator('nav[aria-label="New homes by city"] a[href="/communities/"]').innerText(),'All Communities →');

      assert.equal(await page.locator('#communities').isVisible(),false);
      await page.locator('#browse-communities').click();
      await page.waitForFunction(() => /^\d+ communities$/.test(document.querySelector('#community-count')?.textContent||''));
      assert.equal(await page.locator('#communities').isVisible(),true);
      assert.equal(await page.locator('#community-city').inputValue(),city);
      assert.equal(await page.locator('#city').isDisabled(),true);
      assert.equal(await page.locator('#community-city').isDisabled(),true);
      const links=await page.locator('#community-results a[href^="/communities/"]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')));
      const actual=new Set(links.map(link=>link.split('/').pop().replace('.html','')));
      assert.deepEqual(actual,allowed,city+' community visibility');
      assert.equal(Number.parseInt(await page.locator('#community-count').innerText()),allowed.size);
      const count=Number.parseInt(await page.locator('#count').innerText());
      const expected={Groveland:44,'St. Cloud':43,'Haines City':21,Clermont:0,Davenport:0,'Winter Haven':1}[city];
      // Villa Mar has one verified Coming Soon home.
      const counts={Groveland:44,'St. Cloud':43,'Haines City':21,Clermont:0,Davenport:0,'Winter Haven':1};
      assert.equal(count,counts[city],city+' filtered home count');
      assert.equal(await page.locator('body').evaluate(el=>el.scrollWidth>innerWidth+2),false,city+' horizontal overflow');
      assert.deepEqual(errors,[],city+' page JavaScript errors');
      await page.close();
    }

    const page=await browser.newPage({viewport});
    await page.goto(origin + '/', {waitUntil:'domcontentloaded'});
    await page.waitForFunction(()=>/^\d+ homes?$/.test(document.querySelector('#count')?.textContent||''));
    await page.locator('#browse-communities').click();
    await page.waitForFunction(()=>/^\d+ communities$/.test(document.querySelector('#community-count')?.textContent||''));
    assert.equal(await page.locator('#community-count').innerText(),'6 communities');
    const cityLinks=await page.locator('nav[aria-label="New homes by city"] a[href^="/areas/"]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')));
    assert.equal(new Set(cityLinks).size,cityLinks.length);
    assert.ok(cityLinks.includes('/areas/winter-haven.html'));
    for(const href of cityLinks) assert.ok((await page.request.get(origin+href)).ok(),href);
    assert.equal(await page.locator('body').evaluate(el=>el.scrollWidth>innerWidth+2),false);
    const sitemap=await (await page.request.get(origin+'/sitemap.xml')).text();
    assert.ok(sitemap.includes('https://jus3d.com/areas/winter-haven.html'));
    const styles=await page.locator('.hero').evaluate(el=>getComputedStyle(el).backgroundColor);
    await page.locator('nav[aria-label="New homes by city"] a[href="/areas/winter-haven.html"]').click();
    assert.equal(await page.locator('.hero').evaluate(el=>getComputedStyle(el).backgroundColor),styles);
    await page.goto(origin+'/');
    await page.waitForFunction(()=>/^\d+ homes?$/.test(document.querySelector('#count')?.textContent||''));
    await page.locator('#browse-communities').click();
    await page.waitForFunction(()=>/^\d+ communities$/.test(document.querySelector('#community-count')?.textContent||''));
    assert.equal(await page.locator('#community-results a[href="/communities/villa-mar.html"]').count(),1);
    assert.equal(await page.request.get(origin+'/communities/villa-mar.html').then(r=>r.ok()),true);
    const villa=await browser.newPage({viewport});
    await villa.goto(origin+'/communities/villa-mar.html');
    assert.equal(await villa.getByRole('heading',{name:'Villa Mar',exact:true}).count(),1);
    assert.equal(await villa.getByRole('heading',{name:'Available Homes',exact:true}).count(),1);
    await villa.close();
    await page.close();
  }
  console.log('PASS: desktop/mobile city visibility, counts, SEO fallback, filters, layout');
} finally { await browser.close(); }
