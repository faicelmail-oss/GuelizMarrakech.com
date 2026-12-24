(()=>{
 const el=document.getElementById('estate-config');if(!el)return;
 const C=JSON.parse(el.textContent),form=document.getElementById('estate-filters'),results=document.getElementById('estate-results'),status=document.getElementById('estate-status'),search=document.getElementById('estate-search');
 const lang={fr:'fr-MA',en:'en-US',ar:'ar-MA',es:'es-ES'}[C.locale],money=new Intl.NumberFormat(lang,{maximumFractionDigits:0});
 let all=[];
 function text(tag,value){const n=document.createElement(tag);n.textContent=value;return n}
 function render(){
  const f=new FormData(form),deal=f.get('deal'),type=f.get('type'),period=f.get('period'),budget=Number(f.get('budget')),surface=Number(f.get('surface'));
  const u=new URL(C.search);for(const [k,v] of f.entries())if(v)u.searchParams.set(k,v);search.href=u;
  results.replaceChildren();
  const shown=all.filter(x=>(!deal||x.deal===deal)&&(!type||x.type===type)&&(!period||x.period===period)&&(!budget||(x.price!=null&&x.price<=budget))&&(!surface||(x.surface!=null&&x.surface>=surface)));
  status.textContent=shown.length?'':all.length?C.noMatch:C.empty;
  for(const x of shown){
   if(!/^[a-f0-9]{32}$/.test(x.id)||!C.types[x.type]||!C.deals[x.deal])continue;
   const a=document.createElement('article');
   if(x.photo&&/^[a-f0-9]{32}$/.test(x.photo)){const i=document.createElement('img');i.src=C.backend+'/real-estate/photo/'+x.photo;i.alt=C.types[x.type]+' — '+x.area;i.loading='lazy';a.append(i)}
   a.append(text('small',C.deals[x.deal]),text('h3',C.types[x.type]),text('p',x.area));
   const details=[x.surface?money.format(x.surface)+' '+C.area:'',x.bedrooms!=null?C.bedrooms+': '+x.bedrooms:'',x.bathrooms!=null?C.bathrooms+': '+x.bathrooms:''].filter(Boolean).join(' · ');
   if(details)a.append(text('p',details));
   const attrs=[];for(const [k,v] of Object.entries(x.attributes||{})){const spec=C.attrs?.[k];if(!spec||v==null)continue;const val=spec.opts?spec.opts[v]:money.format(v);if(val)attrs.push(spec.label+': '+val)}
   if(attrs.length){const d=document.createElement('details'),summary=text('summary',({fr:'Caractéristiques',en:'Features',ar:'المواصفات',es:'Características'})[C.locale]);d.append(summary);for(const fact of attrs)d.append(text('p',fact));a.append(d)}
   if(x.description&&x.description[C.locale])a.append(text('p',x.description[C.locale]));
   a.append(text('strong',x.price==null?C.price:money.format(x.price)+' MAD'+(x.period&&C.periods[x.period]?' · '+C.periods[x.period]:'')));
   const href=new URL(C.search);href.searchParams.set('ref',x.id);const c=text('a',C.contact);c.className='estate-secondary';c.href=href;a.append(document.createElement('br'),c);results.append(a);
  }
 }
 form.addEventListener('input',render);form.addEventListener('reset',()=>setTimeout(render,0));form.addEventListener('submit',e=>{e.preventDefault();render()});
 fetch(C.backend+'/real-estate/listings',{credentials:'omit',cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(x=>{all=Array.isArray(x.items)?x.items:[];render()}).catch(()=>{status.textContent=C.error});
})();
