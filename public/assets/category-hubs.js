/* Leaflet maps and clear, localized profile actions. Static HTML is the fallback. */
document.addEventListener('DOMContentLoaded',()=>{
  const el=document.getElementById('hub-map'),json=document.getElementById('hub-map-data');if(!el||!json)return;
  const {rows,landmarks,hotels,tripUi:trip,ui,category,streetTiles}=JSON.parse(json.textContent),cards=[...document.querySelectorAll('.hub-entry')],markers=new Map(),rowBySlug=new Map(rows.map(r=>[r.slug,r]));
  const search=document.getElementById('hub-search'),status=document.getElementById('hub-status'),chips=[...document.querySelectorAll('[data-facet]')],sortBtn=document.getElementById('trip-sort'),tripSearch=document.getElementById('trip-search'),suggestions=document.getElementById('trip-suggestions'),tripStatus=document.getElementById('trip-status'),originName=document.getElementById('trip-origin-name'),pick=document.getElementById('trip-pick');
  const chosen={cuisine:new Set(),kind:new Set(),feature:new Set(),stars:new Set()};let origin=null,nearest=false,picking=false,selectedSlug=null,originLayer,lineLayer,originPointsPromise,streetMode=false,streetLayer,atlasLayer,geoPending=false;let matches=[],activeSuggestion=-1,searchGeneration=0;
  const norm=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  const make=(tag,txt,cls)=>{const a=document.createElement(tag);if(txt)a.textContent=txt;if(cls)a.className=cls;return a};
  function share(url){const full=new URL(url,location.origin).href;if(navigator.share){navigator.share({url:full}).catch(()=>{});return}if(navigator.clipboard){navigator.clipboard.writeText(full).then(()=>{if(status)status.textContent=ui[11]}).catch(()=>{prompt(ui[2],full)});}else prompt(ui[2],full);}
  let map,layer,refs,overview=()=>{};
  function haversine(aCoord,bCoord){if(!aCoord||!bCoord)return Infinity;const rad=Math.PI/180,[a,b]=aCoord,[c,d]=bCoord,dx=(c-a)*rad,dy=(d-b)*rad;const h=Math.sin(dx/2)**2+Math.cos(a*rad)*Math.cos(c*rad)*Math.sin(dy/2)**2;return 6371*2*Math.asin(Math.min(1,Math.sqrt(h)));}
  function localOrigin(r){return !!r?.coord&&haversine(r.coord,[31.635,-8.009])<=25;}
  function distance(coord){
    if(!coord||!origin?.coord||!localOrigin(origin))return Infinity;
    const rad=Math.PI/180,[a,b]=origin.coord,[c,d]=coord,dx=(c-a)*rad,dy=(d-b)*rad;
    const h=Math.sin(dx/2)**2+Math.cos(a*rad)*Math.cos(c*rad)*Math.sin(dy/2)**2;
    return 6371*2*Math.asin(Math.min(1,Math.sqrt(h)));
  }
  function fmt(km){const locale=document.documentElement.lang||'fr';return km<1?new Intl.NumberFormat(locale,{maximumFractionDigits:0}).format(Math.round(km*1000/10)*10)+(lang==='ar'?' م':' m'):new Intl.NumberFormat(locale,{minimumFractionDigits:1,maximumFractionDigits:1}).format(km)+(lang==='ar'?' كم':' km');}
  function route(row){if(!localOrigin(origin))return row.directions;const dest=row.coord?row.coord.join(','):row.n+' '+row.address;return 'https://www.google.com/maps/dir/?api=1&origin='+encodeURIComponent(origin.coord.join(','))+'&destination='+encodeURIComponent(dest)+'&travelmode=walking';}
  function popup(row){const div=make('div','','hub-map-popup'),name=make('strong',row.n),address=make('p',row.address),actions=make('div','','hub-popup-actions');div.append(name,address);div.append(actions);const a=make('a',ui[0]);a.href=row.url;actions.append(a);const dir=make('a',trip[8]);dir.href=route(row);dir.target='_blank';dir.rel='noopener';actions.append(dir);const b=make('button',ui[2]);b.type='button';b.addEventListener('click',()=>share(row.url));actions.append(b);return div;}
  function updateDistances(){
    for(const card of cards){const row=rowBySlug.get(card.dataset.hubSlug),km=distance(row?.coord),badge=card.querySelector('[data-trip-distance]'),a=card.querySelector('[data-trip-route]');
      if(a&&row){a.href=route(row);const label=localOrigin(origin)?trip[8]:ui[1];const text=a.querySelector('span');if(text)text.textContent=label;else a.textContent=label;}
      if(badge){const visible=localOrigin(origin)&&Number.isFinite(km);badge.hidden=!visible;badge.textContent=visible?fmt(km)+' · '+trip[19]:'';}
    }
    const container=document.querySelector('.hub-results');if(container){const ordered=cards.slice().sort((a,b)=>{if(nearest){const delta=distance(rowBySlug.get(a.dataset.hubSlug)?.coord)-distance(rowBySlug.get(b.dataset.hubSlug)?.coord);if(Number.isFinite(delta)&&delta!==0)return delta;if(Number.isFinite(distance(rowBySlug.get(a.dataset.hubSlug)?.coord))!==Number.isFinite(distance(rowBySlug.get(b.dataset.hubSlug)?.coord)))return Number.isFinite(distance(rowBySlug.get(a.dataset.hubSlug)?.coord))?-1:1;}return rowBySlug.get(a.dataset.hubSlug).n.localeCompare(rowBySlug.get(b.dataset.hubSlug).n,lang);});ordered.forEach(c=>container.append(c));}
  }
  function showSelection(row){selectedSlug=row.slug;for(const c of cards)c.classList.toggle('is-map-selected',c.dataset.hubSlug===row.slug);if(lineLayer){lineLayer.clearLayers();if(localOrigin(origin)&&row.coord&&visibleBounds()?.contains(origin.coord))L.polyline([origin.coord,row.coord],{color:'#f7482c',weight:2.4,opacity:.9,dashArray:'6 6',interactive:false}).addTo(lineLayer);}}
  function visibleBounds(){return streetMode?cityBounds:atlasBounds;}
  function renderOriginMarker(){
    if(!originLayer)return;originLayer.clearLayers();
    if(!origin?.coord||!localOrigin(origin)||!visibleBounds()?.contains(origin.coord))return;
    if(Number.isFinite(origin.accuracy)&&origin.accuracy>5&&origin.accuracy<2000)L.circle(origin.coord,{radius:origin.accuracy,color:'#255e99',weight:1,fillColor:'#4899d1',fillOpacity:.13,interactive:false}).addTo(originLayer);
    const marker=L.marker(origin.coord,{title:origin.n,alt:origin.n,keyboard:true,icon:L.divIcon({className:'trip-origin-pin',html:'<span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="6"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg></span>',iconSize:[37,37],iconAnchor:[18,18]}),zIndexOffset:1000});marker.bindTooltip(make('span',origin.n),{direction:'top',offset:[0,-14],className:'trip-origin-tooltip',permanent:true}).addTo(originLayer);
  }
  function showOriginStatus(){
    if(!origin)return;const local=localOrigin(origin);let message;
    if(!local)message=nearbyCopy.abroad+' ('+fmt(haversine(origin.coord,[31.635,-8.009]))+' · '+trip[19]+')';
    else if(!visibleBounds()?.contains(origin.coord))message=category==='health'?nearbyCopy.outsideAtlas:trip[11];
    else message=nearbyCopy.found;
    if(local&&Number.isFinite(origin.accuracy)&&origin.accuracy>0)message+=' · '+nearbyCopy.accuracy+' '+fmt(origin.accuracy/1000);
    tripStatus.textContent=message;
  }
  function setOrigin(r){origin=r;picking=false;pick?.setAttribute('aria-pressed','false');el.classList.remove('trip-picking');originName.textContent=r.n;nearest=localOrigin(r);if(sortBtn){sortBtn.hidden=!nearest;sortBtn.setAttribute("aria-pressed",String(nearest));sortBtn.textContent=nearest?trip[12]:trip[13];}tripSearch.value='';hideSuggestions();queueLabels();
    document.querySelectorAll('[data-origin-index]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.originIndex)===r.idx)));
    renderOriginMarker();if(lineLayer)lineLayer.clearLayers();selectedSlug=null;cards.forEach(c=>c.classList.remove('is-map-selected'));map?.closePopup();showOriginStatus();updateDistances();if(map)overview();
  }
  const iconPaths={hotel:'M5 19V5h14v14M3 19h18M9 8h1m4 0h1m-6 4h1m4 0h1m-4 7v-4h3v4',restaurant:'M4 3v6m4-6v6m4-6v6M4 9a4 4 0 0 0 8 0M8 13v8M18 3v18M18 3c3 3 3 6 3 10h-3',cafe:'M4 8h13v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zm13 1h2a2 2 0 0 1 0 4h-2M3 21h16',night:'M7 3h10v5a5 5 0 0 1-10 0V3Zm5 10v8m-4 0h8M7 7h10',culture:'M3 4h18v16H3zM5 17l5-6 4 4 3-3 4 5',shop:'M3 8h18l-2 13H5L3 8Zm5 0V6a4 4 0 0 1 8 0v2',health:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z',wellness:'M3 10v4m3-7v10M9 10h6m3-3v10m3-7v4',cowork:'M3 7h18v12H3zM8 22h8m-4-3v3',property:'M3 10 12 3l9 7v11H3zM9 21v-7h6v7',services:'M3 7h18v13H3zM8 7V4h8v3M3 12h18m-11 0v3h4v-3',walk:'M12 21v-7m0 2C4 18 2 10 12 3c10 7 8 15 0 13Z'};
  function markerGlyph(){return '<span class="hub-dot"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(iconPaths[category]||iconPaths.services)+'"/></svg></span>';}
  function icon(group=false){return L.divIcon({className:group?'atlas-cluster':'hub-map-pin',html:markerGlyph(),iconSize:[34,34],iconAnchor:[17,17]});}
  // One bounded, georeferenced, illustrated atlas shared across every category.
  const extent=[[31.619,-8.031],[31.650,-7.984]];
  const cityExtent=[[31.40,-8.28],[31.86,-7.73]];let cityBounds;
  const lang=document.documentElement.lang.slice(0,2);
  const words={fr:['Adresses à cet endroit','Recentrer la carte','Carte illustrée','N'],en:['Places in this area','Recenter map','Illustrated map','N'],ar:['أماكن في هذه المنطقة','إعادة توسيط الخريطة','خريطة مرسومة','ش'],es:['Lugares en esta zona','Centrar mapa','Mapa ilustrado','N']}[lang]||['Places in this area','Recenter map','Illustrated map','N'];
  const nearbyCopy={
    fr:{locating:'Recherche de votre position…',found:'Position trouvée. Adresses classées par distance à vol d’oiseau.',outsideAtlas:'Vous êtes dans la région de Marrakech, hors de la carte illustrée. Activez la carte des rues pour voir votre point de départ.',abroad:'Votre position est en dehors de Marrakech. Vous pouvez choisir un point de départ sur la carte.',accuracy:'Précision estimée',denied:'Accès à la position refusé. Autorisez la localisation ou choisissez un point sur la carte.',timeout:'Position non obtenue. Réessayez ou choisissez un point sur la carte.',unavailable:'Position momentanément indisponible. Réessayez ou choisissez un point sur la carte.',street:'Carte des rues',illustrated:'Carte illustrée',streetError:'Carte des rues indisponible. La carte illustrée reste accessible.'},
    en:{locating:'Finding your location…',found:'Location found. Places sorted by straight-line distance.',outsideAtlas:'You are in the Marrakech area, outside the illustrated map. Switch to the street map to see your starting point.',abroad:'Your location is outside Marrakech. Choose a starting point on the map instead.',accuracy:'Estimated accuracy',denied:'Location access denied. Allow location or choose a point on the map.',timeout:'Could not get your location. Try again or choose a point on the map.',unavailable:'Location temporarily unavailable. Try again or choose a point on the map.',street:'Street map',illustrated:'Illustrated map',streetError:'Street map unavailable. The illustrated map remains available.'},
    ar:{locating:'جارٍ تحديد موقعك…',found:'تم تحديد الموقع. العناوين مرتبة حسب المسافة بخط مستقيم.',outsideAtlas:'أنت في منطقة مراكش خارج الخريطة المرسومة. اختر خريطة الشوارع لرؤية نقطة الانطلاق.',abroad:'موقعك خارج مراكش. يمكنك اختيار نقطة بداية على الخريطة.',accuracy:'الدقة التقديرية',denied:'تم رفض إذن الموقع. اسمح بتحديد الموقع أو اختر نقطة على الخريطة.',timeout:'لم يتم تحديد موقعك. أعد المحاولة أو اختر نقطة على الخريطة.',unavailable:'الموقع غير متاح مؤقتاً. أعد المحاولة أو اختر نقطة على الخريطة.',street:'خريطة الشوارع',illustrated:'الخريطة المرسومة',streetError:'خريطة الشوارع غير متاحة. تظل الخريطة المرسومة متاحة.'},
    es:{locating:'Localizando tu posición…',found:'Ubicación encontrada. Direcciones ordenadas por distancia en línea recta.',outsideAtlas:'Estás en la zona de Marrakech, fuera del mapa ilustrado. Activa el mapa de calles para ver el punto de partida.',abroad:'Tu ubicación está fuera de Marrakech. Puedes elegir un punto de partida en el mapa.',accuracy:'Precisión estimada',denied:'Acceso a la ubicación denegado. Permite la ubicación o elige un punto del mapa.',timeout:'No se pudo obtener tu ubicación. Inténtalo otra vez o elige un punto del mapa.',unavailable:'Ubicación temporalmente no disponible. Inténtalo de nuevo o elige un punto del mapa.',street:'Mapa de calles',illustrated:'Mapa ilustrado',streetError:'Mapa de calles no disponible. El mapa ilustrado sigue disponible.'}
  }[lang]||{locating:'Finding your location…',found:'Location found.',outsideAtlas:'Outside the illustrated map.',abroad:'Outside Marrakech.',accuracy:'Estimated accuracy',denied:'Location access denied.',timeout:'Could not locate you.',unavailable:'Location unavailable.',street:'Street map',illustrated:'Illustrated map',streetError:'Street map unavailable.'};
  // Editorial map: real geographic base, small context labels. Icons convey function, not imaginary architecture.
  const refPaths=[
    'M12 21v-8m0 4c-7 1-10-4-7-10 5 0 7 3 7 7m0 3c7 1 10-4 7-10-5 0-7 3-7 7', // garden
    'M7 17v3m10-3v3M5 5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v10a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3ZM5 11h14M8 15h1m6 0h1', // station
    'M3 9 12 3l9 6H3Zm2 3h14m-12 0v7m5-7v7m5-7v7M3 21h18', // theatre
    'M12 21v-8m0 4c-7 1-10-4-7-10 5 0 7 3 7 7m0 3c7 1 10-4 7-10-5 0-7 3-7 7', // El Harti garden
    'M4 8h16l-2 13H6ZM9 8V5a3 3 0 0 1 6 0v3', // shopping
    'M5 21h14m-5 0V6l-2-3-2 3v15m-4-4h3m8 0h3m-9-7h2', // Koutoubia minaret
    'M3 9h18M5 9v12m14-12v12M4 4h16l1 5H3Zm5 17v-6h6v6', // market square
  ];
  let activeRows=rows.filter(r=>r.coord),clusterLayer,atlasBounds;const landmarkMarkers=[];let labelQueued=false;
  function landmarkIcon(r,i){
    return L.divIcon({className:'atlas-landmark',html:'<span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+(refPaths[i]||refPaths[0])+'"/></svg></span>',iconSize:[20,20],iconAnchor:[10,10]});
  }
  function queueLabels(){if(labelQueued||!map)return;labelQueued=true;requestAnimationFrame(()=>{labelQueued=false;placeLandmarkLabels();});}
  function placeLandmarkLabels(){
    if(!map||!landmarkMarkers.length)return;
    const rect=el.getBoundingClientRect(),width=el.clientWidth,height=el.clientHeight;
    const boxFor=node=>{const r=node.getBoundingClientRect();return {x:r.x-rect.x,y:r.y-rect.y,w:r.width,h:r.height};}
    const hit=(a,b,p=3)=>a.x<b.x+b.w+p&&a.x+a.w+p>b.x&&a.y<b.y+b.h+p&&a.y+a.h+p>b.y;
    const inside=b=>b.x>=2&&b.y>=2&&b.x+b.w<=width-2&&b.y+b.h<=height-2;
    const occupied=[...el.querySelectorAll('.hub-map-pin,.atlas-cluster,.trip-origin-pin,.leaflet-control-zoom,.atlas-compass,.atlas-reset,.leaflet-control-scale,.leaflet-control-attribution')].map(boxFor).filter(x=>x.w>0&&x.h>0);
    for(const n of el.querySelectorAll('.atlas-district-title')){const b=boxFor(n);const shown=inside(b)&&!occupied.some(o=>hit(o,b,1));n.style.visibility=shown?'visible':'hidden';if(shown)occupied.push(b);}
    for(const {m} of landmarkMarkers){m.unbindTooltip();const node=m.getElement();if(node){node.style.opacity='1';node.style.pointerEvents='';node.removeAttribute('aria-hidden');node.tabIndex=0;}}
    for(const i of [0,6,5,1,3,2,4]){
      const item=landmarkMarkers[i];if(!item)continue;const {r,m}=item,pt=map.latLngToContainerPoint(r.coord),node=m.getElement();if(!node)continue;
      const symbol={x:pt.x-10,y:pt.y-10,w:20,h:20};
      const visible=inside(symbol)&&origin?.idx!==i&&!occupied.some(o=>hit(o,symbol,1));
      if(!visible){node.style.opacity='0';node.style.pointerEvents='none';node.setAttribute('aria-hidden','true');node.tabIndex=-1;continue;}
      occupied.push(symbol);
      const w=Math.min(155,Math.max(52,r.n.length*6.1+12)),h=r.n.length>25?27:16;
      const opts=[{direction:'top',offset:[0,-10],box:{x:pt.x-w/2,y:pt.y-h-13,w,h}},{direction:'right',offset:[10,0],box:{x:pt.x+13,y:pt.y-h/2,w,h}},{direction:'left',offset:[-10,0],box:{x:pt.x-w-13,y:pt.y-h/2,w,h}},{direction:'bottom',offset:[0,10],box:{x:pt.x-w/2,y:pt.y+13,w,h}}];
      const best=opts.find(o=>inside(o.box)&&!occupied.some(x=>hit(x,o.box,2)));
      if(best){m.bindTooltip(make('span',r.n),{permanent:true,direction:best.direction,offset:best.offset,className:'atlas-landmark-label'});occupied.push(best.box);}
      else{m.bindTooltip(make('span',r.n),{direction:'top',offset:[0,-10],className:'atlas-landmark-label'});}
      m.setZIndexOffset(-200);
    }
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
      m.bindPopup(()=>clusterPopup(group));
      m.addTo(clusterLayer);
    }
    queueLabels();
  }
  function select(row){const marker=markers.get(row.slug);if(!marker||!map)return;map.closePopup();if(localOrigin(origin)&&visibleBounds()?.contains(origin.coord)&&distance(row.coord)>.12){map.fitBounds(L.latLngBounds([origin.coord,row.coord]),{padding:[40,45],maxZoom:16,animate:false});}else map.setView(marker.getLatLng(),16.75,{animate:false});clusters();if(!layer.hasLayer(marker))layer.addLayer(marker);showSelection(row);marker.openPopup();}
  if(window.L){
    atlasBounds=L.latLngBounds(extent);cityBounds=L.latLngBounds(cityExtent);
    map=L.map(el,{scrollWheelZoom:false,keyboard:true,zoomControl:true,zoomSnap:.25,zoomDelta:.75,maxZoom:17.5,maxBounds:atlasBounds.pad(.06),maxBoundsViscosity:1,attributionControl:true}).setView([31.633,-8.010],14);
    map.attributionControl.setPrefix(false);
    atlasLayer=L.imageOverlay('/assets/gueliz-atlas-modern.webp',atlasBounds,{alt:words[2],interactive:false,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · © <a href="https://openmaptiles.org/">OpenMapTiles</a>'}).addTo(map);
    layer=L.layerGroup().addTo(map);refs=L.layerGroup().addTo(map);clusterLayer=L.layerGroup().addTo(map);lineLayer=L.layerGroup().addTo(map);originLayer=L.layerGroup().addTo(map);
    const district=L.divIcon({className:'atlas-district-title',html:'<span>GUÉLIZ</span>',iconSize:[130,30],iconAnchor:[65,15]});
    L.marker([31.641,-8.014],{icon:district,interactive:false,keyboard:false,zIndexOffset:-500}).addTo(refs);
    const medina=L.divIcon({className:'atlas-district-title medina',html:'<span>MÉDINA</span>',iconSize:[110,30],iconAnchor:[55,15]});
    L.marker([31.637,-7.990],{icon:medina,interactive:false,keyboard:false,zIndexOffset:-500}).addTo(refs);
    landmarks.forEach((r,i)=>{
      const m=L.marker(r.coord,{title:r.n,alt:r.n,keyboard:true,icon:landmarkIcon(r,i),zIndexOffset:-100}).addTo(refs);
      landmarkMarkers[i]={r,m};
    });
    rows.filter(r=>r.coord).forEach(r=>{const m=L.marker(r.coord,{title:r.n,alt:r.n,keyboard:true,icon:icon(false)}).bindPopup(()=>popup(r));m.on('click',()=>showSelection(r));m.bindTooltip(make('span',r.n));markers.set(r.slug,m);});
    function mapOverview(){
      const z=map.getBoundsZoom(atlasBounds,true);map.setMinZoom(streetMode?11:Math.max(13,Math.floor(z*4)/4));
      const expanded=el.classList.contains('atlas-expanded');
      const initial=expanded?L.latLngBounds([[31.623,-8.024],[31.644,-7.988]]):L.latLngBounds([[31.630,-8.019],[31.642,-8.002]]);
      if(!expanded)for(const r of activeRows)initial.extend(r.coord);if(localOrigin(origin)&&visibleBounds()?.contains(origin.coord))initial.extend(origin.coord);
      map.fitBounds(initial,{padding:[22,22],maxZoom:expanded?15:15.5,animate:false});clusters();
    }
    // A mobile viewport focuses on Guéliz; panning within the illustrated area reaches the Medina.
    const compass=L.control({position:'topright'});compass.onAdd=()=>{const d=make('div','','atlas-compass');d.innerHTML='<span>'+words[3]+'</span><svg viewBox="0 0 30 42" aria-hidden="true"><path d="M15 2 26 35 15 27 4 35Z" fill="#324843" stroke="#fffdf3" stroke-width="1.5"/><path d="M15 2v25L4 35Z" fill="#c66d4e"/></svg>';return d;};compass.addTo(map);
    const reset=L.control({position:'bottomleft'});reset.onAdd=()=>{const b=make('button',words[1],'atlas-reset');b.type='button';L.DomEvent.disableClickPropagation(b);b.addEventListener('click',()=>overview());return b;};reset.addTo(map);
    L.control.scale({position:'bottomright',imperial:false}).addTo(map);
    map.on('zoomend',clusters);map.on('moveend',queueLabels);overview=mapOverview;map.on('click',e=>{if(picking)setOrigin({n:trip[5],coord:[e.latlng.lat,e.latlng.lng]});});overview();
    const expand=document.getElementById('hub-map-expand');
    expand?.addEventListener('click',()=>{
      const active=el.classList.toggle('atlas-expanded');el.closest('.discovery-layout')?.classList.toggle('map-is-expanded',active);
      expand.setAttribute('aria-expanded',String(active));expand.querySelector('span').textContent=active?expand.dataset.collapse:expand.dataset.expand;
      // Both heights have their own bounded overview.
      map.invalidateSize({pan:false});overview();
    });
    const streetBtn=document.getElementById('health-street-map');
    const streetNote=document.getElementById('health-map-note');
    function switchStreet(enable,failed=false){
      if(!streetBtn||streetMode===enable)return;streetMode=enable;
      streetBtn.setAttribute('aria-pressed',String(enable));streetBtn.textContent=enable?nearbyCopy.illustrated:nearbyCopy.street;
      if(enable){
        map.setMaxBounds(cityBounds);map.setMaxZoom(19);
        streetLayer=L.tileLayer(streetTiles,{maxNativeZoom:19,maxZoom:19,keepBuffer:1,bounds:cityBounds,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>','referrerPolicy':'strict-origin-when-cross-origin'});
        let loaded=0,errors=0;streetLayer.on('tileload',()=>loaded++);streetLayer.on('tileerror',()=>{if(streetMode&&++errors>=3&&!loaded)switchStreet(false,true);});atlasLayer.removeFrom(map);streetLayer.addTo(map);
        refs.removeFrom(map);
      }else{
        if(streetLayer){streetLayer.remove();streetLayer=null;}map.setMaxBounds(atlasBounds.pad(.06));map.setMaxZoom(17.5);atlasLayer.addTo(map);refs.addTo(map);
      }
      renderOriginMarker();overview();if(origin)showOriginStatus();if(failed&&streetNote)streetNote.textContent=nearbyCopy.streetError;
    }
    streetBtn?.addEventListener('click',()=>switchStreet(!streetMode));
    window.addEventListener('resize',()=>{map.invalidateSize();clusters();queueLabels();});
  }else{el.textContent=ui[7];}
  const mealDay=document.getElementById('hub-meal-day'),mealKind=document.getElementById('hub-meal-kind');
  function mealMatches(row){
    const day=mealDay?.value||'',kind=mealKind?.value||'';
    if(!day&&!kind)return true;
    const services=row?.meals||{},sets=kind?[services[kind]||[]]:Object.values(services);
    return sets.some(days=>day===''?days.length>0:days.includes(Number(day)));
  }
  mealDay?.addEventListener('change',()=>refresh());mealKind?.addEventListener('change',()=>refresh());
  function refresh(){
    let count=0,pins=0;const term=norm(search?.value.trim()),visibleSlugs=new Set();
    function match(v,set,all=false){if(!set.size)return true;const values=String(v||'').split(' ');return all?[...set].every(x=>values.includes(x)):[...set].some(x=>values.includes(x));}
    for(const card of cards){
      const visible=(!term||norm(card.dataset.hubSearch).includes(term))&&match(card.dataset.hubStars,chosen.stars)&&match(card.dataset.hubKind,chosen.kind)&&match(card.dataset.hubCuisines,chosen.cuisine)&&match(card.dataset.hubFeatures,chosen.feature,true)&&mealMatches(rowBySlug.get(card.dataset.hubSlug));
      card.hidden=!visible;if(visible){count++;visibleSlugs.add(card.dataset.hubSlug);}
    }
    if(selectedSlug&&!visibleSlugs.has(selectedSlug)){selectedSlug=null;lineLayer?.clearLayers();map?.closePopup();cards.forEach(c=>c.classList.remove('is-map-selected'));}
    activeRows=rows.filter(r=>r.coord&&visibleSlugs.has(r.slug));pins=activeRows.length;clusters();
    const n=document.getElementById('hub-list-count');if(n)n.textContent=count;const c=document.getElementById('hub-map-count');if(c)c.textContent=pins+' / '+count+' · '+ui[5];
    const empty=document.getElementById('hub-empty');if(empty)empty.hidden=count!==0;
  }
  search?.addEventListener('input',refresh);
  chips.forEach(b=>b.addEventListener('click',()=>{const set=chosen[b.dataset.facet],v=b.dataset.value;if(set.has(v))set.delete(v);else set.add(v);b.setAttribute('aria-pressed',String(set.has(v)));refresh();}));
  const allKind=document.getElementById('health-all-types');
  allKind?.addEventListener('click',()=>{chosen.kind.clear();chips.filter(b=>b.dataset.facet==='kind').forEach(b=>b.setAttribute('aria-pressed','false'));allKind.setAttribute('aria-pressed','true');refresh();});
  chips.filter(b=>b.dataset.facet==='kind').forEach(b=>b.addEventListener('click',()=>allKind?.setAttribute('aria-pressed',String(!chosen.kind.size))));
  document.getElementById('hub-reset-filters')?.addEventListener('click',()=>{if(search)search.value='';if(mealDay)mealDay.value='';if(mealKind)mealKind.value='';Object.values(chosen).forEach(set=>set.clear());chips.forEach(b=>b.setAttribute('aria-pressed','false'));allKind?.setAttribute('aria-pressed','true');refresh();});
  sortBtn?.addEventListener('click',()=>{nearest=!nearest;sortBtn.setAttribute('aria-pressed',String(nearest));sortBtn.textContent=nearest?trip[12]:trip[13];updateDistances();});
  document.querySelectorAll('[data-origin-index]').forEach(b=>b.addEventListener('click',()=>{const idx=Number(b.dataset.originIndex),r=landmarks[idx];setOrigin({n:r.n,coord:r.coord,idx});}));
  const geoButton=document.getElementById('trip-geolocation');
  geoButton?.addEventListener('click',()=>{
    if(geoPending)return;
    if(!navigator.geolocation){tripStatus.textContent=nearbyCopy.unavailable;return;}
    geoPending=true;geoButton.disabled=true;geoButton.setAttribute('aria-busy','true');tripStatus.textContent=nearbyCopy.locating;
    function finish(){geoPending=false;geoButton.disabled=false;geoButton.removeAttribute('aria-busy');}
    function fail(err){finish();tripStatus.textContent=err?.code===1?nearbyCopy.denied:err?.code===3?nearbyCopy.timeout:nearbyCopy.unavailable;}
    function success(p){finish();setOrigin({n:trip[6],coord:[p.coords.latitude,p.coords.longitude],accuracy:p.coords.accuracy});}
    try{navigator.geolocation.getCurrentPosition(success,err=>{if(err.code===3)navigator.geolocation.getCurrentPosition(success,fail,{enableHighAccuracy:false,timeout:7000,maximumAge:60000});else fail(err);},{enableHighAccuracy:true,timeout:10000,maximumAge:10000});}catch(err){fail(err);}
  });
  pick?.addEventListener('click',()=>{picking=!picking;pick.setAttribute('aria-pressed',String(picking));el.classList.toggle('trip-picking',picking);tripStatus.textContent=picking?trip[4]:trip[7];if(picking)el.scrollIntoView({block:'nearest',behavior:'smooth'});});
  function hideSuggestions(){if(suggestions){suggestions.hidden=true;suggestions.replaceChildren();}tripSearch?.setAttribute('aria-expanded','false');tripSearch?.removeAttribute('aria-activedescendant');activeSuggestion=-1;matches=[];}
  async function getOrigins(){
    if(!originPointsPromise)originPointsPromise=fetch('/assets/journey-origins.json',{credentials:'same-origin'}).then(r=>r.ok?r.json():Promise.reject(Error('map reference data'))).then(x=>x.points.map(a=>({n:a.n,coord:a.c,a:a.a||[],mapped:true}))).catch(()=>[]);
    return [...landmarks.map((r,idx)=>({n:r.n,coord:r.coord,idx})),...(hotels||[]),...await originPointsPromise];
  }
  async function showSuggestions(){
    const generation=++searchGeneration,term=norm(tripSearch?.value.trim());if(term.length<2){hideSuggestions();return;}
    const source=await getOrigins();if(generation!==searchGeneration)return;matches=[];const seen=new Set();
    for(const o of source.filter(x=>norm(x.n+' '+(x.a||[]).join(' ')).includes(term)).sort((a,b)=>Number(norm(b.n).startsWith(term))-Number(norm(a.n).startsWith(term)))){
      const key=norm(o.n)+'|'+o.coord.map(x=>Math.round(x*1000)).join(',');if(seen.has(key))continue;seen.add(key);matches.push(o);if(matches.length===9)break;
    }
    suggestions.replaceChildren();activeSuggestion=-1;
    if(!matches.length){const li=make('li',trip[9],'trip-no-result');suggestions.append(li);}
    matches.forEach((o,i)=>{const li=make('li',o.n,'trip-option');if(matches.filter(x=>norm(x.n)===norm(o.n)).length>1){const note=make('small',o.coord.map(n=>n.toFixed(5)).join(', '),'trip-option-coord');li.append(note);}li.id='trip-option-'+i;li.setAttribute('role','option');li.setAttribute('aria-selected','false');li.addEventListener('mousedown',e=>e.preventDefault());li.addEventListener('click',()=>setOrigin(o));suggestions.append(li);});
    suggestions.hidden=false;tripSearch.setAttribute('aria-expanded','true');
  }
  tripSearch?.addEventListener('focus',()=>{getOrigins();if(tripSearch.value)showSuggestions();});
  tripSearch?.addEventListener('input',showSuggestions);
  tripSearch?.addEventListener('keydown',e=>{if(e.key==='Escape'){hideSuggestions();return;}if(e.key==='ArrowDown'||e.key==='ArrowUp'){if(!matches.length)return;e.preventDefault();activeSuggestion=(activeSuggestion+(e.key==='ArrowDown'?1:-1)+matches.length)%matches.length;[...suggestions.querySelectorAll('[role=option]')].forEach((x,i)=>x.setAttribute('aria-selected',String(i===activeSuggestion)));tripSearch.setAttribute('aria-activedescendant','trip-option-'+activeSuggestion);}else if(e.key==='Enter'&&(activeSuggestion>=0||matches.length===1)){e.preventDefault();setOrigin(matches[Math.max(0,activeSuggestion)]);}});
  document.addEventListener('click',e=>{if(!e.target.closest('.trip-search-wrap'))hideSuggestions();});
  // The card and matching map marker work as one selection. Existing direct profile links stay unchanged.
  cards.forEach(card=>{const row=rowBySlug.get(card.dataset.hubSlug);if(!row?.coord)return;card.addEventListener('click',e=>{if(e.target.closest('a,button,input'))return;select(row);});card.addEventListener('mouseenter',()=>{const marker=markers.get(row.slug);if(marker&&layer?.hasLayer(marker))marker.getElement()?.classList.add('pin-hover');});card.addEventListener('mouseleave',()=>markers.get(row.slug)?.getElement()?.classList.remove('pin-hover'));});
  updateDistances();
  document.querySelectorAll('[data-hub-share]').forEach(b=>b.addEventListener('click',()=>share(b.dataset.hubShare)));
  document.querySelectorAll('[data-hub-locate]').forEach(b=>b.addEventListener('click',()=>{const marker=markers.get(b.dataset.hubLocate);if(marker&&map){if(window.innerWidth<760)el.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});const row=rows.find(r=>r.slug===b.dataset.hubLocate);if(row)select(row);}}));
});
