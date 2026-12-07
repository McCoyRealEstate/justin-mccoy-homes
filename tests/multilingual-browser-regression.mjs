import assert from 'node:assert/strict';
import { chromium } from 'playwright';

// Real browser test of language persistence and translated public UI.
// Uses ONLY local synthetic inventory; never publishes a fake home.
const origin='http://127.0.0.1:8765';
const translations=[
  ['en','Available Homes','Still interested in Sold Out Fixture?'],
  ['pt-BR','Imóveis disponíveis','Ainda tem interesse em Sold Out Fixture?'],
  ['es','Viviendas disponibles','¿Todavía le interesa Sold Out Fixture?'],
  ['zh-CN','在售住宅','还对 Sold Out Fixture 感兴趣吗？']
];
const browser=await chromium.launch({headless:true});
try {
  for(const viewport of [{width:1440,height:900},{width:390,height:844}]){
    const ctx=await browser.newContext({viewport});
    const page=await ctx.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(origin+'/',{waitUntil:'domcontentloaded'});
    await page.locator('#jm-language').waitFor();
    for(const [language,heading,soldHeading] of translations){
      await page.locator('#jm-language').selectOption(language);
      await page.waitForFunction(l=>document.documentElement.lang===l,language);
      await page.waitForFunction(expected=>document.querySelector('#homes-heading h2')?.textContent.trim()===expected,heading);
      assert.equal(await page.locator('#jm-language').inputValue(),language);
      // Persist the user's preference on city and community routes.
      await page.goto(origin+'/areas/groveland.html');
      await page.locator('#jm-language').waitFor();
      await page.waitForFunction(l=>document.documentElement.lang===l,language);
      assert.equal(await page.locator('#jm-language').inputValue(),language);
      await page.waitForFunction(expected=>document.querySelector('#homes-heading h2')?.textContent.trim()===expected,heading);

      const localizedCityHeading={
        en:'Communities in Groveland',
        'pt-BR':'Comunidades em Groveland',
        es:'Comunidades en Groveland',
        'zh-CN':'Groveland 的社区'
      }[language];
      await page.waitForFunction(expected=>document.querySelector('#city-community-seo h2')?.textContent.trim()===expected,localizedCityHeading);
      assert.equal(await page.locator('#city-community-seo p').count(),0);
      assert.ok(await page.locator('#city-community-seo nav.city-links a').count());
      await page.goto(origin+'/communities/villa-mar.html');
      await page.locator('#jm-language').waitFor();
      await page.waitForFunction(l=>document.documentElement.lang===l,language);
      assert.equal(await page.locator('#jm-language').inputValue(),language);
      await page.waitForFunction(expected=>Array.from(document.querySelectorAll('h2')).some(n=>n.textContent.trim()===expected),heading);
      await page.goto(origin+'/communities/sold-out-fixture.html');
      await page.locator('#jm-language').waitFor();
      await page.waitForFunction(l=>document.documentElement.lang===l,language);
      await page.waitForFunction(expected=>document.querySelector('.community-title h1')?.textContent.trim()===expected,soldHeading);
      assert.equal(await page.locator('#jm-language').inputValue(),language);
      assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'),
        'https://jus3d.com/communities/sold-out-fixture.html');
      await page.goto(origin+'/');
      await page.locator('#jm-language').waitFor();
      await page.waitForFunction(l=>document.documentElement.lang===l,language);
    }
    assert.deepEqual(errors,[],JSON.stringify(viewport)+' language-switch page errors');
    await ctx.close();
  }
  console.log('PASS: English, Portuguese, Spanish and Mandarin language switching and persistence across homepage/city/active/sold-out pages on desktop and mobile');
} finally {await browser.close();}
