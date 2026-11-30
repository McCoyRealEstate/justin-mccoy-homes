(()=>{'use strict';
if(window.jmAnalytics || location.hostname!=='jus3d.com')return;
const id='G-L2BF6D54DT';
const events=new Set(['home_finder_start','view_property','add_favorite','compare_homes','schedule_tour','whatsapp_click','call_click','email_click','incentive_click','virtual_tour_click','view_profile']);
const page=location.origin+location.pathname;
let enabled=false;
function track(name){if(enabled&&events.has(name))window.gtag('event',name,{page_location:page,page_referrer:''});}
window.jmAnalytics={track};
function enable(){if(enabled)return;enabled=true;if(window.gtag){return;}window.dataLayer=window.dataLayer||[];window.gtag=function(){window.dataLayer.push(arguments);};window.gtag('js',new Date());window.gtag('config',id,{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:page,page_referrer:''});window.gtag('event','page_view',{page_location:page,page_referrer:''});const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+id;document.head.append(script);}
function choice(value){try{localStorage.setItem('jm-analytics-consent',value);}catch{}if(value==='yes')enable();else{enabled=false;window['ga-disable-'+id]=true;}}
function preferences(){const prior=document.getElementById('jm-analytics-options');if(prior){prior.remove();return;}const panel=document.createElement('div');panel.id='jm-analytics-options';panel.setAttribute('role','group');panel.setAttribute('aria-label','Analytics preferences');const note=document.createElement('p');note.textContent='Optional analytics helps improve this website. Google Analytics measures visits and interactions. Your contact details and home finder answers are not included in custom events.';panel.append(note);for(const [label,value] of [['Allow analytics','yes'],['Decline analytics','no']]){const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',()=>{window['ga-disable-'+id]=value!=='yes';choice(value);panel.remove();});panel.append(b);}document.getElementById('jm-analytics-preferences').after(panel);}
function init(){const footer=document.querySelector('footer')||document.body;const button=document.createElement('button');button.id='jm-analytics-preferences';button.type='button';button.textContent='Analytics preferences';button.style.cssText='font:inherit;font-size:12px;color:inherit;background:none;border:0;text-decoration:underline;cursor:pointer';button.addEventListener('click',preferences);footer.append(button);try{if(localStorage.getItem('jm-analytics-consent')==='yes')enable();}catch{}}
document.addEventListener('click',e=>{const el=e.target.closest?.('a,button');if(!el)return;const href=el.getAttribute('href')||'';let url;try{url=new URL(href,location.origin);}catch{return;}let event;
if(el.matches('[data-save][aria-pressed="false"]'))event='add_favorite';
else if(el.matches('button.property-details-cta[data-id],.home-card > a'))event='view_property';
else if(el.matches('.property-tour-launch'))event='virtual_tour_click';
else if(href.startsWith('tel:'))event='call_click';
else if(href.startsWith('mailto:'))event='email_click';
else if(['wa.me','api.whatsapp.com','web.whatsapp.com'].includes(url.hostname))event='whatsapp_click';
else if(href.startsWith('sms:')&&/incentiv/i.test(href))event='incentive_click';
else if(href&&url.origin===location.origin){if(url.pathname==='/appointments/')event='schedule_tour';else if(url.pathname==='/compare/')event='compare_homes';else if(url.pathname==='/home-finder/')event='home_finder_start';else if(url.pathname==='/about/')event='view_profile';}
if(event)track(event);
},true);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
