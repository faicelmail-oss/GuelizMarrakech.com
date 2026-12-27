/* Local time and observed weather, alongside the hero headline.
   Shares the existing observation cache and solar model with the landmark artwork. */
(() => {
  'use strict';
  const root=document.querySelector('.gueliz-live-clock');
  if(!root)return;
  const time=root.querySelector('time'), weather=root.querySelector('.gueliz-clock-weather'), icon=root.querySelector('.gueliz-weather-icon'), temp=root.querySelector('.gueliz-weather-temp');
  const lang=document.documentElement.lang||'en', locale=lang==='ar'?'ar-MA-u-nu-latn':lang;
  const format=new Intl.DateTimeFormat(locale,{timeZone:'UTC',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  const labels={fr:['Ensoleillé','Ciel dégagé','Partiellement nuageux','Couvert','Pluie','Brume'],en:['Sunny','Clear night','Partly cloudy','Overcast','Rain','Mist'],ar:['مشمس','ليلة صافية','غائم جزئياً','غائم','مطر','ضباب'],es:['Soleado','Noche despejada','Parcialmente nublado','Cubierto','Lluvia','Niebla']}[lang]||['Sunny','Clear night','Partly cloudy','Overcast','Rain','Mist'];
  const defs='<defs><radialGradient id="gcSun" cx="30%" cy="24%" r="80%"><stop stop-color="#fff5a8"/><stop offset=".48" stop-color="#ffd14f"/><stop offset="1" stop-color="#ec7d16"/></radialGradient><linearGradient id="gcCloud" x1="0" x2=".28" y1="0" y2="1"><stop stop-color="#fff"/><stop offset=".48" stop-color="#eaf0f4"/><stop offset="1" stop-color="#9caebd"/></linearGradient><radialGradient id="gcMoon" cx="35%" cy="28%" r="85%"><stop stop-color="#fff9de"/><stop offset="1" stop-color="#c5c6cf"/></radialGradient><filter id="gcShadow" x="-35%" y="-35%" width="170%" height="190%"><feDropShadow dx="0" dy="2" stdDeviation="1.6" flood-color="#21313b" flood-opacity=".19"/></filter></defs>';
  function sun(x,y,r){let rays='';for(let j=0;j<12;j++){const a=j*Math.PI/6;const cx=Math.cos(a),cy=Math.sin(a);rays+='<path d="M'+(x+cx*(r+3)).toFixed(1)+' '+(y+cy*(r+3)).toFixed(1)+'L'+(x+cx*(r+8)).toFixed(1)+' '+(y+cy*(r+8)).toFixed(1)+'"/>';}return '<g stroke="#ebaa24" stroke-width="2.8" stroke-linecap="round">'+rays+'</g><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="url(#gcSun)" stroke="#ef9b27" stroke-width=".6" filter="url(#gcShadow)"/>';}
  function moon(m,x,y,r){if(!m.moon||!m.phase||m.moon.altitude<=0||m.phase.fraction<.02)return '<g fill="#e2bb57"><path d="M28 10l1.5 4.5 4.5 1.5-4.5 1.5-1.5 4.5-1.5-4.5-4.5-1.5 4.5-1.5z"/><circle cx="48" cy="27" r="2"/><circle cx="14" cy="33" r="1.4"/></g>';const f=m.phase.fraction,sign=m.phase.phase<.5?1:-1,k=(1-2*f)*r;const d='M'+x+' '+(y-r)+' A'+r+' '+r+' 0 0 '+(sign===1?1:0)+' '+x+' '+(y+r)+' Q'+(x+sign*k*2)+' '+y+' '+x+' '+(y-r)+'Z';return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#77879c" opacity=".34"/><path d="'+d+'" fill="url(#gcMoon)" filter="url(#gcShadow)"/>';}
  function cloud(big){return '<path d="'+(big?'M11 45a9 9 0 0 1-1-18 15 15 0 0 1 27-9 13 13 0 0 1 16 11 8 8 0 0 1-1 16Z':'M20 49a8 8 0 0 1 0-16 12 12 0 0 1 22-6 10 10 0 0 1 13 9 7 7 0 0 1-1 13Z')+'" fill="url(#gcCloud)" stroke="#c2cdd5" stroke-width=".55" filter="url(#gcShadow)"/>';}
  function render(m){const w=m.w;if(!w){weather.hidden=true;return;}const dark=m.dark,c=w.cloud,wet=w.rain>0;let kind=wet?4:w.obscured?5:c>=.75?3:c>.13?2:dark?1:0;
    let art=kind===0?sun(32,31,15):kind===1?moon(m,32,31,20):kind===2?(dark?moon(m,23,22,14):sun(24,22,11))+cloud(false):cloud(true);
    if(wet)art+='<g stroke="#4d91c4" stroke-width="2.3" stroke-linecap="round"><path d="M23 50l-3 7M34 50l-3 7M45 50l-3 7"/></g>';
    if(kind===5)art+='<g stroke="#899ba9" stroke-width="2" stroke-linecap="round"><path d="M11 50h41M19 56h30"/></g>';
    icon.innerHTML='<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'+defs+art+'</svg>';
    temp.textContent=Number.isFinite(w.temperatureC)?Math.round(w.temperatureC)+'°C':'';weather.hidden=false;
    const desc=labels[kind]+' · '+temp.textContent+' · GMMX '+format.format(new Date(w.observedAt*1000));
    weather.setAttribute('aria-label',desc);weather.title=desc;
  }
  let timer;
  function paint(){const now=new Date();time.textContent=format.format(now);time.dateTime=now.toISOString();if(window.GuelizSky)render(window.GuelizSky.model(now));}
  async function tick(){clearTimeout(timer);if(document.hidden)return;paint();if(window.GuelizSky){await window.GuelizSky.refresh();paint();}timer=setTimeout(tick,Math.max(100,60000-Date.now()%60000));}
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)tick();else clearTimeout(timer);});
  tick();
})();
