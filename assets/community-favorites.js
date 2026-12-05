/* Community cards use the same full homesite keys as homepage and My Favorites. */
(()=>{'use strict';
const key='jm-favorites-v1',normalize=value=>String(value??'').trim().toLowerCase();
const selector='.home-card button.community-save-home[data-save]';
function read(){try{const v=JSON.parse(localStorage.getItem(key)||'[]');return new Set(Array.isArray(v)?v.map(normalize).filter(Boolean):[])}catch{return new Set()}}
function sync(){const saved=read();for(const button of document.querySelectorAll(selector)){const pressed=saved.has(normalize(button.dataset.save)),state=String(pressed),label=pressed?'Remove from favorites':'Save to favorites',heart=pressed?'♥':'♡';if(button.getAttribute('aria-pressed')!==state)button.setAttribute('aria-pressed',state);if(button.dataset.favoriteLabel!==label){button.dataset.favoriteLabel=label;button.setAttribute('aria-label',label)}if(button.textContent!==heart)button.textContent=heart;}}
document.addEventListener('click',e=>{const button=e.target.closest(selector);if(!button)return;const id=normalize(button.dataset.save);if(!id)return;const saved=read();if(saved.has(id))saved.delete(id);else saved.add(id);try{localStorage.setItem(key,JSON.stringify([...saved]))}catch{return}sync()});
window.addEventListener('storage',e=>{if(e.key===key||e.key===null)sync()});
window.addEventListener('pageshow',sync);
sync();
})();
