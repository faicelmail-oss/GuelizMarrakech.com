/* Leaflet maps and clear, localized profile actions. Static HTML is the fallback. */
document.addEventListener('DOMContentLoaded',()=>{
  const el=document.getElementById('hub-map'),json=document.getElementById('hub-map-data');if(!el||!json)return;
  const {rows,landmarks,ui,category}=JSON.parse(json.textContent),cards=[...document.querySelectorAll('.hub-entry')],markers=new Map();
  const search=document.getElementById('hub-search'),stars=document.getElementById('hub-stars'),status=document.getElementById('hub-status');
  const norm=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  const make=(tag,txt,cls)=>{const a=document.createElement(tag);if(txt)a.textContent=txt;if(cls)a.className=cls;return a};
  function share(url){const full=new URL(url,location.origin).href;if(navigator.share){navigator.share({url:full}).catch(()=>{});return}if(navigator.clipboard){navigator.clipboard.writeText(full).then(()=>{if(status)status.textContent=ui[11]}).catch(()=>{prompt(ui[2],full)});}else prompt(ui[2],full);}
  let map,layer,refs;
  function popup(row){const div=make('div','','hub-map-popup'),name=make('strong',row.n),address=make('p',row.address),actions=make('div','','hub-popup-actions');div.append(name,address,actions);const a=make('a',ui[0]);a.href=row.url;actions.append(a);const dir=make('a',ui[1]);dir.href=row.directions;dir.target='_blank';dir.rel='noopener';actions.append(dir);const b=make('button',ui[2]);b.type='button';b.addEventListener('click',()=>share(row.url));actions.append(b);return div;}
  const iconPaths={hotel:'M5 19V5h14v14M3 19h18M9 8h1m4 0h1m-6 4h1m4 0h1m-4 7v-4h3v4',restaurant:'M5 3v6a3 3 0 0 0 6 0V3M8 3v18m11 0V3c-3 3-4 6-4 10h4',cafe:'M4 8h13v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zm13 1h2a2 2 0 0 1 0 4h-2M3 21h16',night:'M7 3h10v5a5 5 0 0 1-10 0V3Zm5 10v8m-4 0h8M7 7h10',culture:'M3 4h18v16H3zM5 17l5-6 4 4 3-3 4 5',shop:'M3 8h18l-2 13H5L3 8Zm5 0V6a4 4 0 0 1 8 0v2',health:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z',wellness:'M3 10v4m3-7v10M9 10h6m3-3v10m3-7v4',cowork:'M3 7h18v12H3zM8 22h8m-4-3v3',property:'M3 10 12 3l9 7v11H3zM9 21v-7h6v7',services:'M3 7h18v13H3zM8 7V4h8v3M3 12h18m-11 0v3h4v-3',walk:'M12 21v-7m0 2C4 18 2 10 12 3c10 7 8 15 0 13Z'};
  function icon(landmark){return L.divIcon({className:'hub-map-pin'+(landmark?' landmark':''),html:'<span class="hub-dot">'+(landmark?'':'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(iconPaths[category]||iconPaths.services)+'"/></svg>')+'</span>',iconSize:landmark?[17,17]:[23,23],iconAnchor:landmark?[8,8]:[11,11]});}
  if(window.L){
    map=L.map(el,{scrollWheelZoom:false,keyboard:true,zoomControl:true}).setView([31.633,-8.010],14);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxNativeZoom:19,maxZoom:20,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
    layer=L.layerGroup().addTo(map);refs=L.layerGroup().addTo(map);
    const all=[];
    landmarks.forEach(r=>{L.marker(r.coord,{title:r.n,alt:r.n,keyboard:true,icon:icon(true),zIndexOffset:-100}).bindTooltip(make('span',r.n),r.label?{permanent:true,direction:r.label,offset:[0,-4],className:'hub-landmark-label'}:{direction:'top'}).addTo(refs);all.push(r.coord)});
    rows.filter(r=>r.coord).forEach(r=>{const m=L.marker(r.coord,{title:r.n,alt:r.n,keyboard:true,icon:icon(false)}).bindPopup(popup(r)).addTo(layer);m.bindTooltip(make('span',r.n));markers.set(r.slug,m);all.push(r.coord)});
    if(all.length)map.fitBounds(L.latLngBounds(all),{padding:[30,30],maxZoom:15});
    window.addEventListener('resize',()=>map.invalidateSize());
  }else{el.textContent=ui[7];}
  function refresh(){let count=0,pins=0;const term=norm(search?.value.trim()),rating=stars?.value||'';
    for(const card of cards){const visible=(!term||norm(card.dataset.hubSearch).includes(term))&&(!rating||card.dataset.hubStars===rating);card.hidden=!visible;if(visible)count++;const marker=markers.get(card.dataset.hubSlug);if(marker&&map){if(visible){if(!layer.hasLayer(marker))layer.addLayer(marker);pins++;}else layer.removeLayer(marker);}}
    const n=document.getElementById('hub-list-count');if(n)n.textContent=count;const c=document.getElementById('hub-map-count');if(c)c.textContent=pins+' / '+count+' · '+ui[5];}
  search?.addEventListener('input',refresh);stars?.addEventListener('change',refresh);
  document.querySelectorAll('[data-hub-share]').forEach(b=>b.addEventListener('click',()=>share(b.dataset.hubShare)));
  document.querySelectorAll('[data-hub-locate]').forEach(b=>b.addEventListener('click',()=>{const marker=markers.get(b.dataset.hubLocate);if(marker&&map){el.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});map.setView(marker.getLatLng(),16);marker.openPopup();}}));
});
