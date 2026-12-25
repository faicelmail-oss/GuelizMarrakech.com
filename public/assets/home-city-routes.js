/* Progressive enhancement: no external libraries, always preserves real anchor links. */
(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const ribbon = document.querySelector('.urban-ribbon');
  if (ribbon) {
    const links = [...ribbon.querySelectorAll('.urban-route')];
    const track = ribbon.querySelector('.urban-ribbon-track');
    const activate = (item) => {
      const root = track.getBoundingClientRect(), rect = item.getBoundingClientRect();
      track.style.setProperty('--indicator-x', `${rect.left-root.left}px`);
      track.style.setProperty('--indicator-width', `${rect.width}px`);
      track.style.setProperty('--indicator-color', getComputedStyle(item).getPropertyValue('--route-color'));
      track.style.setProperty('--indicator-opacity','1');
    };
    links.forEach(a => {
      a.addEventListener('pointerenter', () => activate(a));
      a.addEventListener('focus', () => activate(a));
    });
    ribbon.addEventListener('pointerleave', () => track.style.setProperty('--indicator-opacity','0'));
    ribbon.addEventListener('focusout', e => { if (!ribbon.contains(e.relatedTarget)) track.style.setProperty('--indicator-opacity','0'); });
  }
  const atlas = document.querySelector('.city-atlas');
  if (!atlas) return;
  const tabs = [...atlas.querySelectorAll('.city-route-tab')];
  const panels = [...atlas.querySelectorAll('.city-route-panel')];
  const tablist = atlas.querySelector('.city-route-tabs');
  const underline = tablist.querySelector('.city-tab-ink');
  let active=0, frame=0, tracerAnimation=null;
  function geometry(animate=false){
    const panel=panels[active], diagram=panel.querySelector('.city-route-diagram'), svg=panel.querySelector('.city-route-canvas');
    const rect=diagram.getBoundingClientRect(); if(!rect.width || !rect.height)return;
    const marks=[...panel.querySelectorAll('.city-stop-marker')].map(e=>{
      const r=e.getBoundingClientRect();return [r.left+r.width/2-rect.left,r.top+r.height/2-rect.top]
    });
    svg.setAttribute('viewBox',`0 0 ${rect.width} ${rect.height}`);
    const [a,b,c,d]=marks;
    const mobile=Math.abs(b[1]-c[1])>25;
    // The softly curved path connects the measured centers, so it remains exact in RTL and all viewports.
    const curve=(p,q,offset)=>{
      const dx=q[0]-p[0],dy=q[1]-p[1];
      if(Math.abs(dx)>Math.abs(dy))return `C ${p[0]+dx*.35} ${p[1]+offset}, ${q[0]-dx*.35} ${q[1]+offset}, ${q[0]} ${q[1]}`;
      const side=dx || (p[0]>rect.width/2 ? 1 : -1);
      const bend=(side>0?1:-1)*Math.min(24,rect.width*.055);
      return `C ${p[0]+bend} ${p[1]+dy*.32}, ${q[0]+bend} ${q[1]-dy*.32}, ${q[0]} ${q[1]}`;
    };
    const path=`M ${a[0]} ${a[1]} ${curve(a,b,mobile?-13:-13)} ${curve(b,c,mobile?0:15)} ${curve(c,d,mobile?13:-13)}`;
    const ink=svg.querySelector('.city-route-path'), ghost=svg.querySelector('.city-route-ghost'), dot=svg.querySelector('.city-route-tracer');
    ink.setAttribute('d',path);ghost.setAttribute('d',path);
    const length=ink.getTotalLength();
    if(animate && !reduce.matches && length){
      if(tracerAnimation)tracerAnimation.cancel();
      ink.animate([{strokeDasharray:`0 ${length}`},{strokeDasharray:`${length} 0`}],{duration:540,easing:'cubic-bezier(.2,.8,.2,1)'});
      let start=0;cancelAnimationFrame(frame);
      const trace = t => {if(!start)start=t;const progress=Math.min((t-start)/540,1),p=ink.getPointAtLength(length*(1-Math.pow(1-progress,3)));dot.setAttribute('cx',p.x);dot.setAttribute('cy',p.y);dot.style.opacity=progress<1?'.9':'0';if(progress<1)frame=requestAnimationFrame(trace);};
      frame=requestAnimationFrame(trace);
    }else{cancelAnimationFrame(frame);dot.style.opacity='0'}
    const t=tabs[active].getBoundingClientRect(), root=tablist.getBoundingClientRect();
    underline.style.setProperty('--tab-x',`${t.left-root.left}px`);
    underline.style.setProperty('--tab-width',`${t.width}px`);
    underline.style.setProperty('--tab-color',getComputedStyle(tabs[active]).getPropertyValue('--line'));
  }
  function select(index, focus=false) {
    active=index;tabs.forEach((tab,i)=>{
      const yes=i===index;tab.setAttribute('aria-selected',String(yes));tab.tabIndex=yes?0:-1;panels[i].hidden=!yes;
    });
    if(focus)tabs[index].focus();
    if(!reduce.matches){
      panels[index].querySelectorAll('.city-stop').forEach((stop,i)=>stop.animate([{opacity:0,translate:'0 7px'},{opacity:1,translate:'0 0'}],{duration:260,delay:35*i,easing:'cubic-bezier(.2,.8,.2,1)',fill:'backwards'}));
    }
    requestAnimationFrame(()=>geometry(true));
  }
  tabs.forEach((tab,i)=>{
    tab.addEventListener('click',()=>select(i));
    tab.addEventListener('keydown',e=>{
      const rtl=getComputedStyle(tablist).direction==='rtl';let next=i;
      if(e.key==='ArrowRight')next=(i+(rtl?2:1))%3;
      else if(e.key==='ArrowLeft')next=(i+(rtl?1:2))%3;
      else if(e.key==='Home')next=0;
      else if(e.key==='End')next=2;
      else return;
      e.preventDefault();select(next,true);
    });
  });
  select(0);
  if('ResizeObserver' in window)new ResizeObserver(()=>geometry(false)).observe(atlas);
  else window.addEventListener('resize',()=>geometry(false));
  if(document.fonts?.ready)document.fonts.ready.then(()=>geometry(false));
})();
