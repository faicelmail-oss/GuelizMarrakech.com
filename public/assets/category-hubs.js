/* Leaflet maps and clear, localized profile actions. Static HTML is the fallback. */
document.addEventListener('DOMContentLoaded',()=>{
  const el=document.getElementById('hub-map'),json=document.getElementById('hub-map-data');if(!el||!json)return;
  const {rows,landmarks,ui,category}=JSON.parse(json.textContent),cards=[...document.querySelectorAll('.hub-entry')],markers=new Map();
  const search=document.getElementById('hub-search'),stars=document.getElementById('hub-stars'),cuisine=document.getElementById('hub-cuisine'),kind=document.getElementById('hub-kind'),feature=document.getElementById('hub-feature'),status=document.getElementById('hub-status');
  const norm=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  const make=(tag,txt,cls)=>{const a=document.createElement(tag);if(txt)a.textContent=txt;if(cls)a.className=cls;return a};
  function share(url){const full=new URL(url,location.origin).href;if(navigator.share){navigator.share({url:full}).catch(()=>{});return}if(navigator.clipboard){navigator.clipboard.writeText(full).then(()=>{if(status)status.textContent=ui[11]}).catch(()=>{prompt(ui[2],full)});}else prompt(ui[2],full);}
  let map,layer,refs;
  function popup(row){const div=make('div','','hub-map-popup'),name=make('strong',row.n),address=make('p',row.address),actions=make('div','','hub-popup-actions');div.append(name,address,actions);const a=make('a',ui[0]);a.href=row.url;actions.append(a);const dir=make('a',ui[1]);dir.href=row.directions;dir.target='_blank';dir.rel='noopener';actions.append(dir);const b=make('button',ui[2]);b.type='button';b.addEventListener('click',()=>share(row.url));actions.append(b);return div;}
  const iconPaths={hotel:'M5 19V5h14v14M3 19h18M9 8h1m4 0h1m-6 4h1m4 0h1m-4 7v-4h3v4',restaurant:'M4 3v6m4-6v6m4-6v6M4 9a4 4 0 0 0 8 0M8 13v8M18 3v18M18 3c3 3 3 6 3 10h-3',cafe:'M4 8h13v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zm13 1h2a2 2 0 0 1 0 4h-2M3 21h16',night:'M7 3h10v5a5 5 0 0 1-10 0V3Zm5 10v8m-4 0h8M7 7h10',culture:'M3 4h18v16H3zM5 17l5-6 4 4 3-3 4 5',shop:'M3 8h18l-2 13H5L3 8Zm5 0V6a4 4 0 0 1 8 0v2',health:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z',wellness:'M3 10v4m3-7v10M9 10h6m3-3v10m3-7v4',cowork:'M3 7h18v12H3zM8 22h8m-4-3v3',property:'M3 10 12 3l9 7v11H3zM9 21v-7h6v7',services:'M3 7h18v13H3zM8 7V4h8v3M3 12h18m-11 0v3h4v-3',walk:'M12 21v-7m0 2C4 18 2 10 12 3c10 7 8 15 0 13Z'};
  function markerGlyph(){return '<span class="hub-dot"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(iconPaths[category]||iconPaths.services)+'"/></svg></span>';}
  function icon(group=false){return L.divIcon({className:group?'atlas-cluster':'hub-map-pin',html:markerGlyph(),iconSize:[34,34],iconAnchor:[17,17]});}
  // One bounded, georeferenced, illustrated atlas shared across every category.
  const extent=[[31.619,-8.031],[31.650,-7.984]];
  const lang=document.documentElement.lang.slice(0,2);
  const words={fr:['Adresses à cet endroit','Recentrer la carte','Carte illustrée','N'],en:['Places in this area','Recenter map','Illustrated map','N'],ar:['أماكن في هذه المنطقة','إعادة توسيط الخريطة','خريطة مرسومة','ش'],es:['Lugares en esta zona','Centrar mapa','Mapa ilustrado','N']}[lang]||['Places in this area','Recenter map','Illustrated map','N'];
  // Simplified, recognizable architectural miniatures at verified landmark points.
  const architecture=[
    '<path d="M4 28 24 19 46 28 25 38Z" fill="#8da77c"/><path d="M10 27V12l12-5 12 6v14l-12 6Z" fill="#286d9c" stroke="#16485f"/><path d="m22 7 12 6-12 6-12-7Z" fill="#6ba2bf"/><path d="M24 28v-8l5-3v9Z" fill="#e1c978"/><path d="M39 28V12m-5 5 5-5 5 5m-8-4 3-6 3 6" fill="none" stroke="#416e51" stroke-width="2.4"/>',
    '<path d="m3 32 19 8 26-11-18-8Z" fill="#bba78c"/><path d="M5 22 17 10 43 15 46 29 22 36 5 30Z" fill="#d4ab81" stroke="#a27e5e"/><path d="m5 22 12-12 26 5-13 12-8-5Z" fill="#ecd2b2"/><path d="M22 36v-14l8 5v6M12 24l5 2v5l-5-2Zm22 2 7-3v5l-7 3Z" fill="#497782"/><path d="M5 21 17 10 25 13" fill="none" stroke="#fff1cd" stroke-width="2"/>',
    '<path d="m3 32 22 9 23-10-22-9Z" fill="#ad9a7f"/><path d="M6 22 24 13 44 22v10l-19 7-19-7Z" fill="#d4ac85" stroke="#a68462"/><path d="M12 20a12 12 0 0 1 24 0l-12 6Z" fill="#e9c88d" stroke="#af945f"/><path d="m14 30 3-3 3 4v5l-6-2Zm12 6v-8l5-2v8m5-2v-8l4-1v7" fill="#83644d"/>',
    '<path d="M4 25 23 14 46 26 26 38Z" fill="#a2bc83" stroke="#688862"/><path d="M5 26 25 35 45 26M15 20l22 10" stroke="#e8d7b4" stroke-width="3"/><g fill="#4a8057" stroke="#39664b"><circle cx="13" cy="21" r="6"/><circle cx="30" cy="20" r="7"/><circle cx="38" cy="28" r="5"/><circle cx="20" cy="29" r="5"/></g>',
    '<path d="m4 30 20 9 23-10-22-9Z" fill="#bcae91"/><path d="M7 16 24 8 43 16v14l-19 8-17-8Z" fill="#e2bb90" stroke="#a68b70"/><path d="m7 16 17-8 19 8-19 8Z" fill="#f3d9ac"/><path d="m10 22 14 6 16-6v8l-16 7-14-7Z" fill="#527b80"/><path d="M17 25v8m8-5v8m7-11v8" stroke="#d3d9cc" stroke-width="1.5"/>',
    '<path d="m5 32 20 8 21-9-23-8Z" fill="#c6a785"/><path d="M7 25 18 20 34 25v9l-16 5-11-6Z" fill="#cc9f76" stroke="#a47c59"/><path d="M24 29V4l8-3 6 4v25l-6 3Z" fill="#c89d6d" stroke="#956c4d"/><path d="m24 4 8-3 6 4-6 4Z" fill="#e8cf9b"/><path d="M29 12v4m0 4v4m6-11v5m0 3v5" stroke="#85634c" stroke-width="2"/><path d="M31 1V-2" stroke="#805b42" stroke-width="2"/>',
    '<path d="M3 27 24 16 47 28 25 40Z" fill="#e7c99e" stroke="#ad8e61"/><path d="M8 26 16 21 23 25 15 30Z" fill="#b56544"/><path d="m26 26 8-5 8 5-8 5Z" fill="#6b8f80"/><path d="m19 32 8-4 8 4-8 5Z" fill="#cb8350"/><path d="M15 30v3l8-5v-3m11 6v3l8-5v-3" stroke="#a77c52" stroke-width="1.5"/>'
  ];
  let activeRows=rows.filter(r=>r.coord),clusterLayer,atlasBounds;
  function landmarkIcon(r,i){
    return L.divIcon({className:'atlas-landmark',html:'<svg viewBox="0 -4 50 46" aria-hidden="true">'+(architecture[i]||architecture[3])+'</svg>',iconSize:[44,42],iconAnchor:[22,37]});
  }
  function clusterPopup(group){const d=make('div','','atlas-cluster-popup');d.append(make('strong',words[0]));for(const row of group){const a=make('a',row.n);a.href=row.url;d.append(a);const detail=make('button',ui[8]);detail.type='button';detail.addEventListener('click',()=>select(row));d.append(detail);}return d;}
  function clusters(){
    if(!map)return;clusterLayer.clearLayers();
    for(const m of markers.values())if(layer.hasLayer(m))layer.removeLayer(m);
    const groups=[];
    for(const r of activeRows){
      const p=map.latLngToLayerPoint(r.coord);
      let g=groups.find(a=>a.some(x=>x.p.distanceTo(p)<40));
      if(g)g.push({r,p});else groups.push([{r,p}]);
    }
    for(const g of groups){
      if(g.length===1){layer.addLayer(markers.get(g[0].r.slug));continue;}
      const group=g.map(x=>x.r),bounds=L.latLngBounds(group.map(r=>r.coord)),center=bounds.getCenter();
      const m=L.marker(center,{icon:icon(true),keyboard:true,title:group.length+' '+words[0]});
      m.bindPopup(clusterPopup(group));m.on('click',()=>{if(map.getZoom()<map.getMaxZoom()-.3){map.closePopup();map.setView(center,Math.min(map.getMaxZoom(),map.getZoom()+1));}});
      m.addTo(clusterLayer);
    }
  }
  function select(row){const marker=markers.get(row.slug);if(!marker||!map)return;map.setView(marker.getLatLng(),map.getMaxZoom(),{animate:false});clusters();if(!layer.hasLayer(marker))layer.addLayer(marker);marker.openPopup();}
  if(window.L){
    atlasBounds=L.latLngBounds(extent);
    map=L.map(el,{scrollWheelZoom:false,keyboard:true,zoomControl:true,zoomSnap:.25,zoomDelta:.75,maxZoom:17.5,maxBounds:atlasBounds.pad(.06),maxBoundsViscosity:1,attributionControl:true}).setView([31.633,-8.010],14);
    map.attributionControl.setPrefix(false);
    L.imageOverlay('/assets/gueliz-atlas-modern.webp',atlasBounds,{alt:words[2],interactive:false,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · <a href="https://openfreemap.org/">OpenFreeMap</a>'}).addTo(map);
    layer=L.layerGroup().addTo(map);refs=L.layerGroup().addTo(map);clusterLayer=L.layerGroup().addTo(map);
    const district=L.divIcon({className:'atlas-district-title',html:'<span>GUÉLIZ</span>',iconSize:[130,30],iconAnchor:[65,15]});
    L.marker([31.641,-8.014],{icon:district,interactive:false,keyboard:false,zIndexOffset:-500}).addTo(refs);
    const medina=L.divIcon({className:'atlas-district-title medina',html:'<span>MÉDINA</span>',iconSize:[110,30],iconAnchor:[55,15]});
    L.marker([31.637,-7.990],{icon:medina,interactive:false,keyboard:false,zIndexOffset:-500}).addTo(refs);
    landmarks.forEach((r,i)=>{
      const m=L.marker(r.coord,{title:r.n,alt:r.n,keyboard:true,icon:landmarkIcon(r,i),zIndexOffset:-100}).addTo(refs);
      m.bindTooltip(make('span',r.n),{permanent:true,direction:i===4?'left':i===5?'left':i===6?'right':'top',offset:[0,-21],className:'atlas-landmark-label'});
    });
    rows.filter(r=>r.coord).forEach(r=>{const m=L.marker(r.coord,{title:r.n,alt:r.n,keyboard:true,icon:icon(false)}).bindPopup(popup(r));m.bindTooltip(make('span',r.n));markers.set(r.slug,m);});
    function overview(){
      const z=map.getBoundsZoom(atlasBounds,true);map.setMinZoom(Math.max(13,Math.floor(z*4)/4));
      const expanded=el.classList.contains('atlas-expanded');
      const initial=expanded?L.latLngBounds([[31.623,-8.024],[31.644,-7.988]]):L.latLngBounds([[31.630,-8.019],[31.642,-8.002]]);
      if(!expanded)for(const r of activeRows)initial.extend(r.coord);
      map.fitBounds(initial,{padding:[22,22],maxZoom:expanded?15:15.5,animate:false});clusters();
    }
    // A mobile viewport focuses on Guéliz; panning within the illustrated area reaches the Medina.
    const compass=L.control({position:'topright'});compass.onAdd=()=>{const d=make('div','','atlas-compass');d.innerHTML='<span>'+words[3]+'</span><svg viewBox="0 0 30 42" aria-hidden="true"><path d="M15 2 26 35 15 27 4 35Z" fill="#324843" stroke="#fffdf3" stroke-width="1.5"/><path d="M15 2v25L4 35Z" fill="#c66d4e"/></svg>';return d;};compass.addTo(map);
    const reset=L.control({position:'bottomleft'});reset.onAdd=()=>{const b=make('button',words[1],'atlas-reset');b.type='button';L.DomEvent.disableClickPropagation(b);b.addEventListener('click',overview);return b;};reset.addTo(map);
    L.control.scale({position:'bottomright',imperial:false}).addTo(map);
    map.on('zoomend',clusters);overview();
    const expand=document.getElementById('hub-map-expand');
    expand?.addEventListener('click',()=>{
      const active=el.classList.toggle('atlas-expanded');el.closest('.discovery-layout')?.classList.toggle('map-is-expanded',active);
      expand.setAttribute('aria-expanded',String(active));expand.querySelector('span').textContent=active?expand.dataset.collapse:expand.dataset.expand;
      // Both heights have their own bounded overview.
      map.invalidateSize({pan:false});overview();
    });
    window.addEventListener('resize',()=>{map.invalidateSize();clusters();});
  }else{el.textContent=ui[7];}
  function refresh(){
    let count=0,pins=0;const term=norm(search?.value.trim()),rating=stars?.value||'',style=kind?.value||'',food=cuisine?.value||'',facility=feature?.value||'',visibleSlugs=new Set();
    function has(v,x){return !x||String(v||'').split(' ').includes(x)}
    for(const card of cards){
      const visible=(!term||norm(card.dataset.hubSearch).includes(term))&&(!rating||card.dataset.hubStars===rating)&&(!style||card.dataset.hubKind===style)&&has(card.dataset.hubCuisines,food)&&has(card.dataset.hubFeatures,facility);
      card.hidden=!visible;if(visible){count++;visibleSlugs.add(card.dataset.hubSlug);}
    }
    activeRows=rows.filter(r=>r.coord&&visibleSlugs.has(r.slug));pins=activeRows.length;clusters();
    const n=document.getElementById('hub-list-count');if(n)n.textContent=count;const c=document.getElementById('hub-map-count');if(c)c.textContent=pins+' / '+count+' · '+ui[5];
    const empty=document.getElementById('hub-empty');if(empty)empty.hidden=count!==0;
  }
  search?.addEventListener('input',refresh);[stars,cuisine,kind,feature].forEach(x=>x?.addEventListener('change',refresh));
  document.getElementById('hub-reset-filters')?.addEventListener('click',()=>{[search,stars,cuisine,kind,feature].forEach(x=>{if(x)x.value=''});refresh();});
  document.querySelectorAll('[data-hub-share]').forEach(b=>b.addEventListener('click',()=>share(b.dataset.hubShare)));
  document.querySelectorAll('[data-hub-locate]').forEach(b=>b.addEventListener('click',()=>{const marker=markers.get(b.dataset.hubLocate);if(marker&&map){el.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});const row=rows.find(r=>r.slug===b.dataset.hubLocate);if(row)select(row);}}));
});
