const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const source=fs.readFileSync('assets/jm-analytics.js','utf8');
function setup(consent,chooser,referrer='',existingTag=true,href='https://jus3d.com/appointments/?private=secret'){
 const calls=[],listeners={};
 const element=()=>({append(){},addEventListener(){},querySelector(){return null;}});
 const document={referrer,readyState:'complete',head:element(),body:element(),createElement:element,querySelector:()=>null,getElementById:id=>id==='jm-contact-choice'&&chooser?{}:null,addEventListener:(name,fn)=>listeners[name]=fn};
 const window=existingTag?{gtag:(...args)=>calls.push(args)}:{};
 vm.runInNewContext(source,{window,document,URL,location:new URL(href),localStorage:{getItem:()=>consent,setItem(){}}});
 function click(href,inside=false,selectors=[]){const el={getAttribute:()=>href,matches:s=>s.split(',').some(part=>selectors.includes(part.trim())),closest:()=>inside?{}:null};listeners.click({target:{closest:()=>el}});}
 return {click,calls,window};
}
test('direct and chooser calls, SMS, incentive and WhatsApp count once',()=>{
 const a=setup('yes',true);
 a.click('tel:+14075725398');a.click('tel:4075725398');a.click('tel:+14075725398',true);
 a.click('sms:+14075725398?body=incentives');a.click('sms:+14075725398?body=incentives',true);
 a.click('sms:+14075725398?body=hello');a.click('sms:+14075725398?body=hello',true);
 a.click('https://wa.me/123?text=incentives',true);a.click('https://wa.me/123?text=hello',true);
 a.click('mailto:test@example.com');
 assert.deepEqual(a.calls.map(x=>x[1]),['call_click','incentive_click','sms_click','incentive_click','whatsapp_click','email_click']);
 for(const call of a.calls){assert.equal(call[2].page_location,'https://jus3d.com/appointments/');assert.equal(Object.keys(call[2]).length,2);}
 const b=setup('yes',false);b.click('tel:+14075725398');b.click('sms:+14075725398');assert.deepEqual(b.calls.map(x=>x[1]),['call_click','sms_click']);
});
test('declined consent blocks all events and allowlist rejects unknown names',()=>{
 const a=setup('no',false);a.click('tel:+14075725398');a.window.jmAnalytics.track('tour_request_started');assert.equal(a.calls.length,0);
 const b=setup('yes',false);b.window.jmAnalytics.track('unknown');b.window.jmAnalytics.track('home_finder_complete');assert.deepEqual(b.calls.map(x=>x[1]),['home_finder_complete']);
});

test('organic traffic attribution keeps only the external HTTP(S) origin after consent',()=>{
 const a=setup('yes',false,'https://www.google.com/search?q=private#fragment',false);
 const queued=a.window.dataLayer.map(args=>Array.from(args));
 const config=queued.find(x=>x[0]==='config');
 const view=queued.find(x=>x[0]==='event'&&x[1]==='page_view');
 for(const params of [config[2],view[2]]){
  assert.equal(params.page_location,'https://jus3d.com/appointments/');
  assert.equal(params.page_referrer,'https://www.google.com/');
 }
 assert.equal(config[2].send_page_view,false);
 assert.equal(config[2].allow_google_signals,false);
 assert.equal(config[2].allow_ad_personalization_signals,false);
 assert.equal(queued.filter(x=>x[0]==='event'&&x[1]==='page_view').length,1);
 a.window.jmAnalytics.track('call_click');
 const event=Array.from(a.window.dataLayer.at(-1));
 assert.equal(event[2].page_referrer,'https://www.google.com/');
 assert.ok(!JSON.stringify(a.window.dataLayer).includes('private'));
 for(const input of ['','not a url','file:///tmp/private','https://jus3d.com/collections/?private=secret']){
  const b=setup('yes',false,input);b.window.jmAnalytics.track('email_click');assert.equal(b.calls[0][2].page_referrer,'');
 }
 const c=setup('no',false,'https://www.google.com/',false);
 c.window.jmAnalytics.track('email_click');assert.equal(c.window.dataLayer,undefined);
});


test('buyer cards measure favorite additions and property detail intent across all route types',()=>{
 const a=setup('yes',true);
 // Homepage and community hearts, plus the Finder heart with no data-save.
 a.click('',false,['[data-save][aria-pressed="false"]']);
 a.click('',false,['button.save-home[aria-pressed="false"]']);
 a.click('',false,['button.save-home[aria-pressed="true"]']);
 a.click('',false,['[data-save][aria-pressed="true"]']);
 // Existing property buttons and community links plus Finder, Compare and Favorites anchors.
 a.click('',false,['button.property-details-cta[data-id]']);
 a.click('/?home=PRIVATE123',false,['.home-card > a','a[data-jm-property]']);
 for(const route of ['finder','compare','collections'])a.click('/?home=PRIVATE123&return='+route,false,['a[data-jm-property]']);
 a.click('tel:+16893216555');
 a.click('/appointments/?home=PRIVATE123');
 assert.deepEqual(a.calls.map(x=>x[1]),['add_favorite','add_favorite','view_property','view_property','view_property','view_property','view_property','call_click','schedule_tour']);
 for(const call of a.calls){assert.equal(call[2].page_location,'https://jus3d.com/appointments/');assert.equal(Object.keys(call[2]).length,2);}
 assert.ok(!JSON.stringify(a.calls).includes('PRIVATE123'));
 const b=setup('no',true,'https://www.google.com/');
 b.click('',false,['button.save-home[aria-pressed="false"]']);
 b.click('/?home=PRIVATE123',false,['a[data-jm-property]']);
 b.click('tel:+16893216555');
 assert.equal(b.calls.length,0);
});


test('only approved social campaign labels are configured after consent',()=>{
 const base='https://jus3d.com/appointments/';
 const params='utm_source=instagram&utm_medium=social&utm_campaign=inventory_updates';
 const a=setup('yes',false,'https://instagram.com/private?token=secret',false,base+'?'+params+'&email=secret&fbclid=secret#secret');
 const config=a.window.dataLayer.find(x=>x[0]==='config')[2];
 assert.equal(config.campaign_source,'instagram');
 assert.equal(config.campaign_medium,'social');
 assert.equal(config.campaign_name,'inventory_updates');
 assert.equal(config.page_location,base);
 assert.equal(config.page_referrer,'https://instagram.com/');
 assert.ok(!JSON.stringify(a.window.dataLayer).includes('secret'));
 for(const [query,referrer] of [[params+'&utm_source=facebook',''],[params.replace('inventory_updates','private'),''],[params.replace('social','cpc'),''],[params.replace('instagram','unknown'),''],[params,'https://jus3d.com/areas/'],['private=secret','https://google.com/']]){
  const b=setup('yes',false,referrer,false,base+'?'+query);
  const c=b.window.dataLayer.find(x=>x[0]==='config')[2];
  assert.equal(c.campaign_source,undefined);assert.equal(c.campaign_medium,undefined);assert.equal(c.campaign_name,undefined);
 }
 const declined=setup('no',false,'',false,base+'?'+params);
 assert.equal(declined.window.dataLayer,undefined);
});
