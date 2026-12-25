'use strict';
(()=>{
 // Marrakech is UTC+1 in this holiday interval; January 2 local time restores the ordinary site.
 const START=Date.parse('2026-12-24T23:00:00Z'),END=Date.parse('2027-01-01T23:00:00Z');
 const active=()=>Date.now()>=START&&Date.now()<END;
 if(!active()||!document.body||document.documentElement.classList.contains('gueliz-holiday-2026'))return;
 const root=document.documentElement;
 const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
 const mobile=window.matchMedia('(max-width: 600px)');
 root.classList.add('gueliz-holiday-2026');
 // Tiny hand-drawn evergreen sprig and red berries: the original logo stays unchanged.
 const brand=document.querySelector('header .wordmark');
 let sprig=null;
 if(brand){
  brand.classList.add('holiday-wordmark');sprig=document.createElement('span');sprig.className='gueliz-holiday-sprig';sprig.setAttribute('aria-hidden','true');
  sprig.innerHTML='<svg viewBox="0 0 34 27" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><g fill="none" stroke="#28624b" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 22C13 13 21 7 30 3M10 17l-1-8m3 6l8 0m-4-4l-1-7m4 5l8 0m-3-3l1-5M8 20l-5-7m8 4l8 1"/><path d="M7 23C16 20 24 18 31 16M14 21l3 5m2-7l4 4m2-6l4 3"/></g><circle cx="9" cy="21" r="2.6" fill="#d94236"/><circle cx="14" cy="22" r="2.4" fill="#b82729"/><circle cx="12" cy="17.5" r="2.1" fill="#e2513d"/></svg>';
  brand.appendChild(sprig);
 }
 let canvas=null,ctx=null,particles=[],frame=0,last=0,painted=0,w=0,h=0,resizeTimer=0,expiry=0;
 const choose=(a,b)=>a+Math.random()*(b-a);
 function flake(reset=false){
  return {x:choose(0,w),y:reset?choose(-32,-4):choose(-12,h),r:choose(1.05,2.4),speed:choose(13,25),phase:choose(0,Math.PI*2),drift:choose(4,11),alpha:choose(.37,.69),shape:Math.random()<.17,angle:choose(0,Math.PI/3)};
 }
 function fit(){
  if(!canvas||!ctx)return;
  w=Math.max(1,canvas.clientWidth);h=Math.max(1,canvas.clientHeight);
  const dpr=Math.min(window.devicePixelRatio||1,1.5);
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);
  const target=Math.min(mobile.matches?12:26,Math.max(9,Math.round(w/(mobile.matches?36:53))));
  particles=Array.from({length:target},()=>flake());last=0;painted=0;
 }
 function drawSnow(t){
  if(!canvas||!ctx||document.hidden||reduced.matches||!active()){frame=0;return;}
  if(!last)last=t;
  const dt=Math.min(.05,(t-last)/1000);last=t;
  for(let i=0;i<particles.length;i++){
   let p=particles[i];p.y+=p.speed*dt;p.x+=Math.sin(t/1450+p.phase)*p.drift*dt;
   if(p.y>h+12){particles[i]=flake(true);continue}
   if(p.x<-12)p.x=w+12;if(p.x>w+12)p.x=-12;
  }
  // 30 fps is adequate for this slow ambient motion, without competing with the map.
  if(t-painted>=30){
   ctx.clearRect(0,0,w,h);painted=t;
   for(const p of particles){
    ctx.globalAlpha=p.alpha;ctx.lineWidth=.55;
    ctx.fillStyle='#fffef9';ctx.strokeStyle='#92aab0';
    if(p.shape){
     ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.angle+t/21000);
     ctx.lineCap='round';ctx.lineWidth=.8;
     const radius=p.r*2.15;
     ctx.beginPath();for(let j=0;j<6;j++){const a=j*Math.PI/3;ctx.moveTo(0,0);ctx.lineTo(Math.cos(a)*radius,Math.sin(a)*radius)}
     ctx.stroke();ctx.restore();
    }else{
     ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fill();ctx.stroke();
    }
   }
   ctx.globalAlpha=1;
  }
  frame=window.requestAnimationFrame(drawSnow);
 }
 function stop(){
  if(frame){window.cancelAnimationFrame(frame);frame=0}
  if(canvas){canvas.remove();canvas=null;ctx=null;particles=[]}
  last=0;
 }
 function resume(){
  if(!active()||document.hidden||reduced.matches)return;
  if(!canvas){
   canvas=document.createElement('canvas');canvas.className='gueliz-holiday-snow';canvas.setAttribute('aria-hidden','true');canvas.setAttribute('inert','');
   canvas.setAttribute('role','presentation');document.body.appendChild(canvas);
   ctx=canvas.getContext('2d',{alpha:true});if(!ctx){stop();return}fit();
  }
  if(!frame){last=0;frame=window.requestAnimationFrame(drawSnow)}
 }
 function visible(){if(document.hidden){if(frame)window.cancelAnimationFrame(frame);frame=0;last=0}else resume()}
 function resize(){window.clearTimeout(resizeTimer);resizeTimer=window.setTimeout(fit,140)}
 function preference(){if(reduced.matches)stop();else resume()}
 function finish(){
  stop();window.clearTimeout(resizeTimer);window.clearTimeout(expiry);
  root.classList.remove('gueliz-holiday-2026');brand?.classList.remove('holiday-wordmark');sprig?.remove();
  document.removeEventListener('visibilitychange',visible);window.removeEventListener('resize',resize);
  reduced.removeEventListener?.('change',preference);
 }
 document.addEventListener('visibilitychange',visible);
 window.addEventListener('resize',resize,{passive:true});
 reduced.addEventListener?.('change',preference);
 expiry=window.setTimeout(finish,Math.max(1,END-Date.now()));
 resume();
})();
