(() => {
 'use strict';
 const root=document.querySelector('.gx-explorer'); if(!root)return;
 const media=matchMedia('(prefers-reduced-motion: reduce)'), tabs=[...root.querySelectorAll('.gx-tab')], panels=[...root.querySelectorAll('.gx-panel')], steps=[...root.querySelectorAll('.gx-progress button')], rail=root.querySelector('.gx-tab-window'), tablist=root.querySelector('.gx-tabs'), indicator=root.querySelector('.gx-tab-indicator'), index=root.querySelector('.gx-index'), all=root.querySelector('.gx-all'), stage=root.querySelector('.gx-stage'), star=root.querySelector('.gx-star');
 if(tabs.length!==6 || panels.length!==6 || !rail || !indicator || !index || !all)return;
 let active=0, angle=0, touch=null, drawn=false;
 root.classList.add('gx-ready');
 index.setAttribute('inert','');
 index.setAttribute('aria-hidden','true');
 const line=()=>{const t=tabs[active].getBoundingClientRect(),r=tablist.getBoundingClientRect();indicator.style.setProperty('--gx-line-x',`${t.left-r.left}px`);indicator.style.setProperty('--gx-line-w',`${t.width}px`)};
 const reveal=()=>{if(drawn || media.matches)return; drawn=true;root.classList.add('gx-drawing');setTimeout(()=>root.classList.remove('gx-drawing'),1150)};
 if('IntersectionObserver' in window){const obs=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){reveal();obs.disconnect()}},{threshold:.2});obs.observe(root)}else reveal();
 function select(i,focus=false,animate=true){
  i=(i+tabs.length)%tabs.length; const prev=active;active=i;
  tabs.forEach((t,j)=>{const yes=j===i;t.setAttribute('aria-selected',String(yes));t.tabIndex=yes?0:-1;panels[j].hidden=!yes;steps[j]?.setAttribute('aria-current',String(yes))});
  if(focus)tabs[i].focus({preventScroll:true});
  if(animate){tabs[i].scrollIntoView({block:'nearest',inline:'nearest',behavior:media.matches?'instant':'smooth'})}
  requestAnimationFrame(line);
  if(prev!==i && !media.matches && animate){
   angle+=i>prev?45:-45;star.style.rotate=angle+'deg';
   root.querySelectorAll('.gx-path').forEach((path,j)=>path.animate([{strokeDashoffset:'.75'},{strokeDashoffset:'0'}],{duration:500,delay:j*40,easing:'cubic-bezier(.15,.7,.25,1)'}));
   panels[i].querySelectorAll('a').forEach((a,j)=>{
    a.animate([{opacity:0,translate:'0 11px',filter:'blur(1.5px)'},{opacity:1,translate:'0 0',filter:'blur(0px)'}],{duration:360,delay:j*47,fill:'backwards',easing:'cubic-bezier(.18,.8,.24,1)'});
   });
  }
 }
 function toggle(force){
  const yes=typeof force==='boolean'?force:all.getAttribute('aria-expanded')!=='true';
  all.setAttribute('aria-expanded',String(yes));index.classList.toggle('gx-index-open',yes);
  index.toggleAttribute('inert',!yes);index.setAttribute('aria-hidden',String(!yes));
  if(!yes && index.contains(document.activeElement))all.focus({preventScroll:true});
 }
 all.addEventListener('click',()=>toggle());
 root.addEventListener('keydown',e=>{if(e.key==='Escape'&&all.getAttribute('aria-expanded')==='true'){e.preventDefault();toggle(false);all.focus({preventScroll:true})}});
 tabs.forEach((t,i)=>{
  t.addEventListener('click',()=>select(i));
  t.addEventListener('keydown',e=>{let next=i;const rtl=getComputedStyle(tablist).direction==='rtl';if(e.key==='ArrowRight')next=i+(rtl?-1:1);else if(e.key==='ArrowLeft')next=i+(rtl?1:-1);else if(e.key==='Home')next=0;else if(e.key==='End')next=tabs.length-1;else return;e.preventDefault();select(next,true)});
 });
 steps.forEach((s,i)=>s.addEventListener('click',()=>select(i)));
 stage.addEventListener('touchstart',e=>{if(e.touches.length===1)touch=[e.touches[0].clientX,e.touches[0].clientY]}, {passive:true});
 stage.addEventListener('touchcancel',()=>touch=null,{passive:true});
 stage.addEventListener('touchend',e=>{if(!touch)return;const t=e.changedTouches[0];const dx=t.clientX-touch[0],dy=t.clientY-touch[1];touch=null;if(Math.abs(dx)>64&&Math.abs(dx)>Math.abs(dy)*1.35)select(active+(dx<0?1:-1)*(getComputedStyle(root).direction==='rtl'?-1:1));},{passive:true});
 select(0,false,false);
 if('ResizeObserver' in window)new ResizeObserver(line).observe(tablist);
 else addEventListener('resize',line);
 if(document.fonts?.ready)document.fonts.ready.then(line);
})();
