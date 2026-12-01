const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const source=fs.readFileSync('assets/jm-analytics.js','utf8');
function setup(consent,chooser){
 const calls=[],listeners={};
 const element=()=>({append(){},addEventListener(){},querySelector(){return null;}});
 const document={readyState:'complete',head:element(),body:element(),createElement:element,querySelector:()=>null,getElementById:id=>id==='jm-contact-choice'&&chooser?{}:null,addEventListener:(name,fn)=>listeners[name]=fn};
 const window={gtag:(...args)=>calls.push(args)};
 vm.runInNewContext(source,{window,document,URL,location:new URL('https://jus3d.com/appointments/?private=secret'),localStorage:{getItem:()=>consent,setItem(){}}});
 function click(href,inside=false){const el={getAttribute:()=>href,matches:()=>false,closest:()=>inside?{}:null};listeners.click({target:{closest:()=>el}});}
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
