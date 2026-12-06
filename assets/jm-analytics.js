(()=>{'use strict';
if(window.jmAnalytics || location.hostname!=='jus3d.com')return;
const id='G-L2BF6D54DT';
const events=new Set(['home_finder_start','home_finder_complete','view_property','add_favorite','compare_homes','schedule_tour','tour_request_started','call_click','sms_click','whatsapp_click','email_click','incentive_click','virtual_tour_click','view_profile']);
const page=location.origin+location.pathname;
// Preserve traffic-source attribution without sending referring paths, queries or fragments.
// Never infer a referrer when the browser withholds it. Analytics remains opt-in.
const referrer=(()=>{try{const u=new URL(document.referrer);return /^https?:$/.test(u.protocol)&&u.origin!==location.origin?u.origin+'/':'';}catch{return '';}})();
// Accept only known public campaign labels, never arbitrary URL values.
// Read after opt-in; keep page_location and referrer sanitization unchanged.
function approvedCampaign(){
  try {
    const q=new URL(location.href).searchParams;
    const sources=new Set(['instagram','facebook','linkedin']);
    const campaigns=new Set(['inventory_updates','community_guides','consultant_profile','home_search']);
    for(const key of ['utm_source','utm_medium','utm_campaign'])if(q.getAll(key).length!==1)return {};
    const source=q.get('utm_source'),medium=q.get('utm_medium'),name=q.get('utm_campaign');
    if(!sources.has(source)||medium!=='social'||!campaigns.has(name))return {};
    if(document.referrer){try{if(new URL(document.referrer).origin===location.origin)return {};}catch{}}
    return {campaign_source:source,campaign_medium:'social',campaign_name:name};
  }catch{return {};}
}
let enabled=false;
function track(name){if(enabled&&events.has(name))window.gtag('event',name,{page_location:page,page_referrer:referrer});}
window.jmAnalytics={track};
function enable(){if(enabled)return;enabled=true;if(window.gtag){return;}window.dataLayer=window.dataLayer||[];window.gtag=function(){window.dataLayer.push(arguments);};window.gtag('js',new Date());window.gtag('config',id,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:page,page_referrer:referrer,...approvedCampaign()});window.gtag('event','page_view',{page_location:page,page_referrer:referrer});const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+id;document.head.append(script);}
function choice(value){
  try{localStorage.setItem('jm-analytics-consent',value);}catch{}
  window['ga-disable-'+id]=value!=='yes';
  if(value==='yes')enable();else enabled=false;
}
function preferences(trigger){
  if(document.getElementById('jm-cookie-banner'))return;
  const panel=document.createElement('section');panel.id='jm-cookie-banner';panel.setAttribute('role','region');panel.setAttribute('aria-labelledby','jm-cookie-heading');
  const heading=document.createElement('h2');heading.id='jm-cookie-heading';heading.textContent='Your privacy matters';
  const note=document.createElement('p');note.textContent='We use optional Google Analytics cookies to understand website usage and improve your home search. Declining all disables optional analytics; essential features remain available.';
  const actions=document.createElement('div');actions.className='jm-cookie-actions';
  for(const [label,value] of [['Decline All','no'],['Allow All','yes']]){
    const b=document.createElement('button');b.type='button';b.className='jm-cookie-'+value;b.textContent=label;
    b.addEventListener('click',()=>{choice(value);panel.remove();if(trigger)trigger.focus();});actions.append(b);
  }
  panel.append(heading,note,actions);document.body.append(panel);
  let frame=0,closed=false,controls=[];
  const position=()=>{
    const viewport=window.visualViewport;
    const height=viewport?viewport.height+viewport.offsetTop:window.innerHeight;
    const visible=controls.filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden');
    const top=Math.min(height,...visible.map(e=>e.getBoundingClientRect().top));
    const bottom=Math.max(16,window.innerHeight-top+12);
    const maxHeight=Math.max(0,window.innerHeight-bottom-16);
    // Avoid writing identical styles (and avoid resize feedback).
    if(panel.style.bottom!==bottom+'px')panel.style.bottom=bottom+'px';
    if(panel.style.maxHeight!==maxHeight+'px')panel.style.maxHeight=maxHeight+'px';
  };
  const schedule=()=>{if(!closed&&!frame)frame=requestAnimationFrame(()=>{frame=0;if(panel.isConnected)position();});};
  // Inventory updates change hundreds of unrelated DOM nodes. Observe only
  // the fixed contact controls whose geometry can affect the fixed banner.
  const controlObserver=new MutationObserver(schedule);
  const resize=new ResizeObserver(schedule);
  resize.observe(panel);
  const bindControls=()=>{
    const next=[document.getElementById('connect-toggle'),document.getElementById('connect-options')].filter(Boolean);
    if(next.length===controls.length&&next.every((e,i)=>e===controls[i]))return;
    controlObserver.disconnect();
    for(const e of controls)resize.unobserve(e);
    controls=next;
    const parents=new Set(controls.map(e=>e.parentElement).filter(Boolean));
    for(const parent of parents)controlObserver.observe(parent,{subtree:true,childList:true,attributes:true,attributeFilter:['class','style','hidden','aria-expanded']});
    for(const e of controls)resize.observe(e);
    schedule();
  };
  // The shared contact widget is inserted/replaced as a direct body child.
  // Never watch arbitrary inventory descendants or body-wide attributes.
  const bodyObserver=new MutationObserver(()=>{if(!panel.isConnected)cleanup();else bindControls();});
  bodyObserver.observe(document.body,{childList:true});
  function cleanup(){
    if(closed)return;closed=true;
    bodyObserver.disconnect();controlObserver.disconnect();resize.disconnect();
    cancelAnimationFrame(frame);
    window.removeEventListener('resize',schedule);window.removeEventListener('scroll',schedule,true);
    window.visualViewport?.removeEventListener('resize',schedule);window.visualViewport?.removeEventListener('scroll',schedule);
  }
  window.addEventListener('resize',schedule);window.addEventListener('scroll',schedule,true);
  window.visualViewport?.addEventListener('resize',schedule);window.visualViewport?.addEventListener('scroll',schedule);
  bindControls();position();
  panel.addEventListener('click',()=>{if(!panel.isConnected)cleanup();});
  if(trigger)actions.firstElementChild.focus();
}
function init(){
  const style=document.createElement('style');style.textContent='#jm-cookie-banner{position:fixed;z-index:2147483000;left:16px;bottom:calc(16px + env(safe-area-inset-bottom,0px));width:min(420px,calc(100% - 32px));max-height:calc(100dvh - 32px);overflow:auto;box-sizing:border-box;background:#071b30;color:#fff;border:1px solid #d8b372;border-radius:14px;padding:18px;box-shadow:0 8px 32px #0005;font:14px/1.45 system-ui,sans-serif}#jm-cookie-banner h2{font:600 18px/1.3 system-ui,sans-serif;margin:0 0 8px;color:#fff}#jm-cookie-banner p{margin:0 0 14px;color:#d3e0eb}.jm-cookie-actions{display:grid;grid-template-columns:1fr 1fr;gap:8px}.jm-cookie-actions button{font:600 13px/1.3 system-ui,sans-serif;min-height:44px;padding:8px;border:1px solid #d8b372;border-radius:7px;cursor:pointer}.jm-cookie-no{background:#071b30;color:white}.jm-cookie-yes{background:#d8b372;color:#071b30}#jm-cookie-settings{font:inherit;display:inline;font:inherit;color:inherit;background:none;border:0;margin:0;padding:0;vertical-align:baseline;text-decoration:underline;text-underline-offset:3px;cursor:pointer;white-space:nowrap}#jm-cookie-banner button:focus-visible,#jm-cookie-settings:focus-visible{outline:2px solid #fff;outline-offset:3px}';document.head.append(style);
  const footer=document.querySelector('footer')||document.body;
  const button=document.createElement('button');button.id='jm-cookie-settings';button.type='button';button.textContent='Privacy & Cookies';button.addEventListener('click',()=>preferences(button));const disclosure=footer.querySelector('.jm-footer-inner > p');if(disclosure){disclosure.append(document.createTextNode(' '),button);}else footer.append(button);
  let saved=null;try{saved=localStorage.getItem('jm-analytics-consent');}catch{}
  if(saved==='yes')choice('yes');else if(saved==='no')choice('no');else preferences();
}
document.addEventListener('click',e=>{if(!enabled)return;const el=e.target.closest?.('a,button');if(!el)return;const href=el.getAttribute('href')||'';let url;try{url=new URL(href,location.origin);}catch{return;}let event;
// Capture buyer intent consistently across homepage, city, community and buyer-tool cards.
if(el.matches('[data-save][aria-pressed="false"],button.save-home[aria-pressed="false"]'))event='add_favorite';
else if(el.matches('button.property-details-cta[data-id],.home-card > a,a[data-jm-property]'))event='view_property';
else if(el.matches('.property-tour-launch'))event='virtual_tour_click';
else if(href.startsWith('tel:')){if(el.closest('#jm-contact-choice')||!document.getElementById('jm-contact-choice')||!href.replace(/[^0-9]/g,'').match(/^(?:1)?4075725398$/))event='call_click';}
else if(href.startsWith('mailto:'))event='email_click';
else if(['wa.me','api.whatsapp.com','web.whatsapp.com'].includes(url.hostname))event=el.closest('#jm-contact-choice')&&/incentiv/i.test(href)?'incentive_click':'whatsapp_click';
else if(href.startsWith('sms:')){if(el.closest('#jm-contact-choice')||!document.getElementById('jm-contact-choice'))event=/incentiv/i.test(href)?'incentive_click':'sms_click';}
else if(href&&url.origin===location.origin){if(url.pathname==='/appointments/')event='schedule_tour';else if(url.pathname==='/compare/')event='compare_homes';else if(url.pathname==='/home-finder/')event='home_finder_start';else if(url.pathname==='/about/')event='view_profile';}
if(event)track(event);
},true);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
