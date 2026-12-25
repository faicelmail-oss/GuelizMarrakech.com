/* A living ink sketch: the original responsive image is never replaced. */
(() => {
  'use strict';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const figure = document.querySelector('.district-landmark-art');
  const img = figure?.querySelector('img');
  if (!img || !('IntersectionObserver' in window) || !('ResizeObserver' in window)) return;
  const canvas = document.createElement('canvas');
  canvas.className = 'landmark-motion-layer';
  canvas.setAttribute('aria-hidden', 'true');
  Object.assign(canvas.style, {
    position:'absolute', pointerEvents:'none', display:'block', opacity:'0',
    maxWidth:'none', maxHeight:'none', zIndex:'1', direction:'ltr'
  });
  const ctx = canvas.getContext('2d', {alpha:true});
  if (!ctx) return;
  // Preserve the image's layout, alt text, native responsive sources and crop.
  if (getComputedStyle(figure).position === 'static') figure.style.position='relative';
  figure.append(canvas);
  const W=1000,H=750,DURATION=4800;
  let sx=1,sy=1,visible=false,raf=0,start=0,last=0,played=false,ready=false;
  const patches = [
    // Garden palms / café palms / cinema approach / theatre palms
    [57,77,108,74,2.4,.15], [12,122,89,87,1.9,1.9],
    [503,1,297,207,4.0,.7], [817,76,176,139,3.0,2.1],
    [411,422,161,119,2.5,2.8], [832,441,164,132,2.2,1.6],
    // The small flag uses the same image pixels, anchored on the pole.
    [744,461,29,53,2.6,3.1]
  ].map(p => {
    const buffer=document.createElement('canvas');
    return {p,buffer,c:buffer.getContext('2d')};
  });
  const smooth=x=>Math.min(1,Math.max(0,x));
  function fit() {
    if (!img.complete || !img.naturalWidth) return;
    const i=img.getBoundingClientRect(), f=figure.getBoundingClientRect();
    const aspect=img.naturalWidth/img.naturalHeight;
    const w=Math.min(i.width,i.height*aspect), h=w/aspect;
    // The approved CSS places the object at center bottom.
    canvas.style.left=(i.left-f.left+(i.width-w)/2)+'px';
    canvas.style.top=(i.top-f.top+i.height-h)+'px';
    canvas.style.width=w+'px'; canvas.style.height=h+'px';
    canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
    sx=canvas.width/W;sy=canvas.height/H;
    for(const {p,buffer} of patches){buffer.width=Math.ceil(p[2]*sx);buffer.height=Math.ceil(p[3]*sy);}
    ready=w>0&&h>0;
  }
  function source(c,x,y,w,h,dx,dy,dw,dh) {
    c.drawImage(img,x*sx,y*sy,w*sx,h*sy,dx,dy,dw,dh);
  }
  function warp(patch,t,env) {
    const {p,buffer,c}=patch,[x,y,w,h,amp,phase]=p;
    const bw=buffer.width,bh=buffer.height,flag=x===744;
    c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,bw,bh);
    c.setTransform(bw/w,0,0,bh/h,0,0);
    // Fine strips bend the original ink, instead of rotating a rectangular cutout.
    for(let row=0;row<h;row+=2){
      const sh=Math.min(2,h-row);
      const f=flag?Math.sin(row*.17+t*5):Math.sin(t*1.6+phase+row*.026);
      const dy=flag?Math.sin(Math.PI*row/h):Math.pow(1-row/h,.65);
      const shift=amp*f*dy*env;
      source(c,x+Math.max(0,-shift),y+row,w-Math.abs(shift),sh,Math.max(0,shift),row,w-Math.abs(shift),sh);
      // Fill the tiny exposed edge with the original pixels.
      if(shift>0)source(c,x,y+row,shift,sh,0,row,shift,sh);
      if(shift<0)source(c,x+w+shift,y+row,-shift,sh,w+shift,row,-shift,sh);
    }
    // Feather the patches into the untouched watercolor. The pole stays fixed.
    c.globalCompositeOperation='destination-in';
    let g=c.createLinearGradient(0,0,w,0);
    const edge=flag?.19:.115;
    g.addColorStop(0,'transparent');g.addColorStop(edge,'black');g.addColorStop(1-edge,'black');g.addColorStop(1,'transparent');
    c.fillStyle=g;c.fillRect(0,0,w,h);
    g=c.createLinearGradient(0,0,0,h);
    g.addColorStop(0,'transparent');g.addColorStop(.075,'black');g.addColorStop(.83,'black');g.addColorStop(1,'transparent');
    c.fillStyle=g;c.fillRect(0,0,w,h);c.globalCompositeOperation='source-over';
    ctx.drawImage(buffer,x,y,w,h);
  }
  function stroke(col,weight,draw) {
    ctx.strokeStyle=col;ctx.lineWidth=weight;ctx.lineCap='round';ctx.lineJoin='round';
    ctx.beginPath();draw(ctx);ctx.stroke();
  }
  function water(t,env) {
    ctx.save();ctx.globalAlpha=env*.78;
    // Actual bowl and pool, not a second fountain. Short water arcs and ripples.
    for(let k=0;k<4;k++){
      const p=(t*.85+k*.25)%1, a=1-p;
      ctx.globalAlpha=env*(.2+.65*a);
      stroke(k%2?'#9ccdd3':'#d9ece2',.65,c=>{c.moveTo(336,351);c.quadraticCurveTo(336+(k-1.5)*5,337+p*3,336+(k-1.5)*(8+p*2),354);});
    }
    for(let k=0;k<4;k++){
      const p=(t*.5+k*.25)%1;
      ctx.globalAlpha=env*Math.sin(p*Math.PI)*.65;
      stroke(k%2?'#dceab2':'#9ed0d2',.75,c=>{c.ellipse(336,408,6+p*34,1+p*2,0,0,Math.PI*2);});
    }
    ctx.restore();
  }
  const frames=[[199,584,28,37],[245,584,26,37],[291,584,27,37]];
  function posters(t,env) {
    // The existing illustrated posters cycle vertically, no fabricated film ads.
    for(let i=0;i<frames.length;i++) {
      const [x,y,w,h]=frames[i],next=frames[(i+1)%frames.length];
      const p=smooth((t-(.7+i*.22))/.65), q=p*p*(3-2*p);
      if(!p)continue;
      ctx.save();ctx.globalAlpha=env;ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
      source(ctx,x,y,w,h,x,y-h*q,w,h);
      source(ctx,...next,x,y+h*(1-q),w,h);
      ctx.restore();
    }
  }
  function walker(x,y,scale,phase,dir,coat,env) {
    ctx.save();ctx.translate(x,y);ctx.scale(scale*dir,scale);
    ctx.globalAlpha=env;ctx.fillStyle='rgba(72,52,32,.16)';ctx.beginPath();ctx.ellipse(0,1,4,1.1,0,0,Math.PI*2);ctx.fill();
    const step=Math.sin(phase*8),bob=Math.abs(step)*.65;
    ctx.translate(0,-bob);
    stroke('#45392e',1.25,c=>{c.moveTo(0,-7);c.lineTo(step*2.7,-3);c.lineTo(step*3.4,0);c.moveTo(0,-7);c.lineTo(-step*2.5,-3);c.lineTo(-step*3.2,0);});
    ctx.fillStyle=coat;ctx.strokeStyle='#4d4034';ctx.lineWidth=.55;
    ctx.beginPath();ctx.moveTo(-2.2,-14);ctx.quadraticCurveTo(0,-15,2.1,-13.6);ctx.lineTo(1.7,-6.5);ctx.lineTo(-1.6,-6.5);ctx.closePath();ctx.fill();ctx.stroke();
    stroke('#544231',.8,c=>{c.moveTo(-1.7,-13);c.lineTo(-2.7-step*1.2,-8.7);c.moveTo(1.8,-13);c.lineTo(2.6+step*1.3,-9);});
    ctx.fillStyle='#bd986d';ctx.beginPath();ctx.ellipse(0,-17,1.8,2.15,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.restore();
  }
  function life(t,env){
    // Within the perspective of the entranceways: modest scale, muted ink.
    const p=smooth((t-.35)/3.7), q=smooth((t-.55)/3.4);
    walker(208+p*44,697-p*21,.76-p*.14,t,1,'#725b43',env*Math.sin(p*Math.PI));
    walker(318+p*39,676+p*26,.59+p*.16,t+.4,1,'#866c58',env*Math.sin(p*Math.PI));
    walker(695+q*19,695-q*17,.73-q*.15,t+.2,1,'#78674c',env*Math.sin(q*Math.PI));
    walker(789+q*29,676+q*23,.58+q*.17,t+.8,1,'#a78e69',env*Math.sin(q*Math.PI));
    walker(751+q*17,372,.42,t,1,'#b19163',env*.82*Math.sin(q*Math.PI));
  }
  function stop(){
    if(raf)cancelAnimationFrame(raf);raf=0;start=0;last=0;canvas.style.opacity='0';
    ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,canvas.width,canvas.height);
  }
  function frame(now){
    if (!visible||reduce.matches||document.hidden||!ready){stop();return;}
    if (!start)start=now;
    const ms=now-start;
    if(ms>=DURATION){stop();return;}
    if(now-last>=33){
      last=now;ctx.setTransform(sx,0,0,sy,0,0);ctx.clearRect(0,0,W,H);
      // Fade to the exact original on both ends; no abrupt freeze or jump.
      const env=Math.min(smooth(ms/420),smooth((DURATION-ms)/650));
      const t=ms/1000;canvas.style.opacity='1';
      patches.forEach(p=>warp(p,t,env));water(t,env);posters(t,env);life(t,env);
    }
    raf=requestAnimationFrame(frame);
  }
  function play(){
    if(reduce.matches||!visible||!ready||document.hidden||raf)return;
    start=0;last=0;raf=requestAnimationFrame(frame);
  }
  function initial(){fit();if(visible&&!played&&ready){played=true;play();}}
  new ResizeObserver(initial).observe(img);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;if(visible)initial();else stop();},{threshold:.08}).observe(figure);
  img.addEventListener('load',initial);
  figure.addEventListener('pointerenter',play,{passive:true});
  figure.addEventListener('pointerdown',play,{passive:true});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  reduce.addEventListener?.('change',()=>{if(reduce.matches)stop();else{played=false;initial();}});
  initial();
})();
