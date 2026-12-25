/* Guéliz original axonometric district map. Exact same geographic transform as render_district_map.py.
   The underlying map depicts real mapped roads and building footprints, with stylised elevation.
   Served locally; no WebGL, API key, or external map script needed. */
window.GuelizDistrict=(()=>{
 const W=3000,H=2900,S=1.05,LAT=31.636,LNG=-8.014,A=-18*Math.PI/180,C=Math.cos(A),SN=Math.sin(A),PITCH=.75;
 const bounds=[[0,0],[H,W]],colors={food:'#e65236',night:'#784dac',hotel:'#ad6735',culture:'#225bbb',shop:'#df8b1d',health:'#248b7b',wellness:'#cf3d82',property:'#327c4f',services:'#546275',walk:'#4d8c36'};
 const paths={food:'M4 3v7c0 3 6 3 6 0V3M7 3v18M17 3c-3 3-3 7 0 9h3M20 3v18',night:'M3 3h18l-9 10L3 3Zm9 10v8M7 21h10',hotel:'M3 18V5m18 13v-7H3m0 4h18M6 11V8h5v3m2 0V8h5a3 3 0 0 1 3 3',culture:'M3 21h18M5 18V9m5 9V9m4 9V9m5 9V9M2 7l10-5 10 5Z',shop:'M3 8h18l-1 13H4L3 8Zm5 1V6a4 4 0 0 1 8 0v3',health:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6V3Z',wellness:'M3 10v4m3-7v10m12-10v10m3-7v4M6 12h12',property:'M3 11l9-8 9 8v10H3V11Zm6 10v-7h6v7',services:'M3 7h18v14H3V7Zm5 0V3h8v4M3 12h18m-11 0v3h4v-3',walk:'M12 21v-7m0 0c-6 0-8-4-7-8 4 0 6 2 7 5 1-3 3-5 7-5 1 4-1 8-7 8Z'};
 let map,layer,pending=[],catalog=[],init=false,flat=false,resizeObserver,geographyReady=false;
 function project(c){const x=(c[1]-LNG)*111320*Math.cos(LAT*Math.PI/180),y=(LAT-c[0])*111320;return [H-(H/2+(x*SN+y*C)*S*PITCH),W/2+(x*C-y*SN)*S]}
 const icon=(group)=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[group]+'"/></svg>';
 function markerElement(d){const a=document.createElement('span');a.className='district-pin';a.style.setProperty('--pin',colors[d.c]||'#546275');a.innerHTML=icon(d.c);return a.outerHTML}
 function render(){
  if(!map||!layer||!geographyReady)return;
  const root=document.getElementById('district-count');
  if(root){const n=pending.filter(d=>catalog[d.index]).length;root.textContent=n+' / '+pending.length+' '+root.dataset.label}
  layer.clearLayers();
  // Individual markers at each real mapped coordinate; only identical shared-premises coordinates share one popup.
  const groups=[];
  for(const d of pending){const c=catalog[d.index];if(!c)continue;const pos=flat?c:project(c),key=c.map(v=>Number(v).toFixed(6)).join(',');
    const g=groups.find(g=>g.key===key);
    if(g)g.items.push(d);else groups.push({items:[d],pos,key});
  }
  for(const g of groups){
    const d=g.items[0],title=g.items.map(a=>a.n).join(' · '),small=map.getZoom()-map.getMinZoom()<1.25,sz=small?20:29;
    const m=L.marker(g.pos,{title,alt:title,keyboard:true,icon:L.divIcon({className:'district-leaf-pin'+(small?' district-pin-compact':''),html:markerElement(d),iconSize:[sz,sz+2],iconAnchor:[Math.floor(sz/2),sz+1]})}).addTo(layer);
    const label=document.createElement('span');label.textContent=g.items.length===1?d.n:g.items.slice(0,3).map(a=>a.n).join(' · ')+(g.items.length>3?'…':'');
    m.bindTooltip(label,{direction:'top',offset:[0,-17]});
    if(g.items.length===1)m.on('click',()=>location.assign(d.profile));
    else m.bindPopup(()=>{
       const list=document.createElement('nav');list.className='district-pin-list';list.style.cssText='max-height:230px;overflow:auto;min-width:145px';
       for(const entry of g.items){const a=document.createElement('a');a.textContent=entry.n;a.href=entry.profile;a.style.cssText='display:block;padding:7px 0;border-bottom:1px solid #e6e2d9;line-height:1.35';list.append(a)}
       return list;
    },{maxWidth:270});
  }
 }
 function start(useFlat=false){const el=document.getElementById('map');if(!window.L){el.textContent=el.dataset.unavailable;return}if(map){resizeObserver?.disconnect();map.remove();el.replaceChildren()}flat=useFlat;geographyReady=flat;const b=flat?L.latLngBounds([31.615,-8.041],[31.652,-7.986]):L.latLngBounds(bounds);
 map=L.map(el,{crs:flat?L.CRS.EPSG3857:L.CRS.Simple,minZoom:flat?10:-7,maxZoom:flat?21:4,zoomSnap:0,zoomDelta:.75,scrollWheelZoom:false,maxBounds:b,maxBoundsViscosity:1,zoomControl:true,attributionControl:false});
 let fitZoom=map.getBoundsZoom(b,true);
 const initialCenter=flat?[31.6348,-8.0115]:project([31.6348,-8.0115]),initialOffset=1.77;
 map.setMinZoom(fitZoom);map.setMaxZoom(fitZoom+3);map.setView(initialCenter,fitZoom+initialOffset,{animate:false,reset:true});
 const attribution='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · © <a href="https://openmaptiles.org/">OpenMapTiles</a>';
 // Credits remain accessible on the map in compliance with both data licenses.
 // Show the required attribution for at least five seconds once the image is visible;
 // then collapse it to a small information control, unless the reader is interacting.
 const creditControl=L.control({position:'bottomright'});let creditBox;
 creditControl.onAdd=()=>{creditBox=document.createElement('details');creditBox.className='district-map-credits';creditBox.open=true;
  const labels={fr:'Crédits de la carte',en:'Map credits',ar:'مصادر الخريطة',es:'Créditos del mapa'},label=labels[document.documentElement.lang.slice(0,2)]||labels.en;
  const summary=document.createElement('summary');summary.setAttribute('aria-label',label);summary.title=label;summary.innerHTML='<span aria-hidden="true">i</span>';
  const links=document.createElement('div');links.className='district-credit-links';links.innerHTML=attribution;
  creditBox.append(summary,links);L.DomEvent.disableClickPropagation(creditBox);L.DomEvent.disableScrollPropagation(creditBox);return creditBox;};
 creditControl.addTo(map);
 function collapseCredit(){setTimeout(()=>{if(creditBox?.isConnected&&!creditBox.matches(':hover')&&!creditBox.contains(document.activeElement))creditBox.open=false;},5000)}
 if(flat){L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxNativeZoom:19,maxZoom:21}).addTo(map);collapseCredit();}
 else{const im=L.imageOverlay('/assets/district-map.webp?v=fullhero3',b,{attribution,alt:'Guéliz — carte topographique stylisée',interactive:false}).addTo(map);im.on('load',()=>{geographyReady=true;render();collapseCredit()});im.on('error',()=>{geographyReady=false;el.setAttribute('aria-label',el.dataset.unavailable);})}
 layer=L.layerGroup().addTo(map);map.on('zoomend',render);render();
 // The hero width changes after fonts/images and the scrollbar settle. Refit the exact
 // geographic image at its overview zoom, rather than preserving a stale pixel origin.
 const fitAfterResize=()=>{if(!map)return;const wasOverview=Math.abs(map.getZoom()-fitZoom-initialOffset)<.01;
   map.invalidateSize({pan:false,animate:false});const next=map.getBoundsZoom(b,true);
   fitZoom=next;map.setMinZoom(next);map.setMaxZoom(next+3);
   if(wasOverview)map.setView(initialCenter,next+initialOffset,{animate:false,reset:true});
   render();
 };
 if(typeof ResizeObserver==='function'){resizeObserver=new ResizeObserver(()=>fitAfterResize());resizeObserver.observe(el);}
 document.fonts?.ready.then(()=>fitAfterResize());
 }
 function setup(coords){catalog=coords;if(init)return;init=true;start();}
 function update(list,all){pending=list.map(d=>({...d,index:all.indexOf(d)}));render()}
 const short={all:['Tout','All','الكل','Todo'],food:['Manger','Food','مطاعم','Comer'],night:['Sortir','Nightlife','سهر','Ocio'],hotel:['Hôtels','Hotels','فنادق','Hoteles'],culture:['Culture','Culture','ثقافة','Cultura'],shop:['Shopping','Shopping','تسوق','Compras'],health:['Santé','Health','صحة','Salud'],wellness:['Sport','Wellness','رياضة','Deporte'],property:['Immobilier','Property','عقار','Inmuebles'],services:['Services','Services','خدمات','Servicios'],walk:['Jardins','Parks','حدائق','Parques']};
 function filters(cats,langIndex,fn){const box=document.getElementById('district-filters');if(!box)return;box.replaceChildren();Object.entries(cats).forEach(([key,txt])=>{const b=document.createElement('button');b.type='button';b.dataset.mapFilter=key;b.setAttribute('aria-pressed',String(key==='all'));b.innerHTML=(key==='all'?'<span class="district-all">✳</span>':icon(key))+'<span></span>';b.querySelector('span:last-child').textContent=short[key]?.[langIndex]||txt[langIndex];b.title=txt[langIndex];b.setAttribute('aria-label',txt[langIndex]);b.style.setProperty('--pin',colors[key]||'#263b2b');b.addEventListener('click',()=>fn(key));box.append(b)})}
 return {setup,update,filters};
})();
