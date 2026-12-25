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
  const artSource=new Image();
  let requestedSource='';
  artSource.decoding='async';
  let sx=1,sy=1,visible=false,raf=0,start=0,last=0,played=false,ready=false;
  const patches = [
    // Garden palms / café palms / cinema approach / theatre palms
    [57,77,108,74,3.3,.15], [12,122,89,87,2.8,1.9],
    [503,1,297,207,6.1,.7], [817,76,176,139,4.5,2.1],
    [411,422,161,119,4.0,2.8], [832,441,164,132,4.0,1.6]
  ].map(p => {
    const buffer=document.createElement('canvas');
    return {p,buffer,c:buffer.getContext('2d')};
  });
  const smooth=x=>Math.min(1,Math.max(0,x));
  function fit() {
    if (!img.complete || !img.naturalWidth) return;
    const url=img.currentSrc||img.src;
    if(url!==requestedSource){ready=false;stop();requestedSource=url;artSource.src=url;}
    if(!artSource.complete||!artSource.naturalWidth)return;
    const i=img.getBoundingClientRect(), f=figure.getBoundingClientRect();
    const aspect=artSource.naturalWidth/artSource.naturalHeight;
    const w=Math.min(i.width,i.height*aspect), h=w/aspect;
    // The approved CSS places the object at center bottom.
    canvas.style.left=(i.left-f.left+(i.width-w)/2)+'px';
    canvas.style.top=(i.top-f.top+i.height-h)+'px';
    canvas.style.width=w+'px'; canvas.style.height=h+'px';
    canvas.width=artSource.naturalWidth;canvas.height=artSource.naturalHeight;
    sx=canvas.width/W;sy=canvas.height/H;
    for(const {p,buffer} of patches){buffer.width=Math.ceil(p[2]*sx);buffer.height=Math.ceil(p[3]*sy);}
    ready=w>0&&h>0;
  }
  function source(c,x,y,w,h,dx,dy,dw,dh) {
    c.drawImage(artSource,x*sx,y*sy,w*sx,h*sy,dx,dy,dw,dh);
  }
  function warp(patch,t,env) {
    const {p,buffer,c}=patch,[x,y,w,h,amp,phase]=p;
    const bw=buffer.width,bh=buffer.height,flag=x===744;
    c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,bw,bh);
    c.setTransform(bw/w,0,0,bh/h,0,0);
    // Fine strips bend the original ink, instead of rotating a rectangular cutout.
    for(let row=0;row<h;row+=2){
      const sh=Math.min(2,h-row);
      const f=Math.sin(t*1.35+phase+row*.009)+.22*Math.sin(t*2.7+phase*.6+row*.023);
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
    ctx.save();ctx.globalAlpha=env*.86;
    // Keep the tiled borders and pedestal fixed; move only the pool's reflective surface.
    ctx.save();ctx.beginPath();ctx.moveTo(251,397);ctx.lineTo(422,397);ctx.lineTo(467,421);ctx.lineTo(201,421);ctx.closePath();
    ctx.moveTo(329,396);ctx.lineTo(345,396);ctx.lineTo(349,411);ctx.lineTo(324,411);ctx.closePath();
    ctx.clip('evenodd');
    for(let y=397;y<422;y+=1.5){
      let dx=Math.sin(t*3+y*.46)*1.6*env;
      source(ctx,194+dx,y,278,1.5,194,y,278,1.5);
    }
    for(let i=0;i<8;i++){
      const n=(t*.42+i/8)%1,x=220+i*29;
      ctx.globalAlpha=env*Math.sin(n*Math.PI)*.78;
      stroke(i%2?'#e4f0a8':'#a9d8df',1,c=>{c.moveTo(x-3+n*5,406+Math.sin(i)*5);c.quadraticCurveTo(x+7+n*7,403+Math.sin(i)*5,x+15+n*6,406+Math.sin(i)*5);});
    }
    ctx.restore();
    // A continuous fountain jet rises from the real nozzle and falls back into the bowl.
    const jetX=336,jetY=329;
    for(let side of [-1,1]){
      const landing=jetX+side*15;
      ctx.globalAlpha=env*.88;
      stroke('#367d95',1.45,c=>{c.moveTo(jetX,jetY);c.bezierCurveTo(jetX+side*3,309,landing,324,landing,350);});
      stroke('#d8f6f7',.88,c=>{c.moveTo(jetX,jetY);c.bezierCurveTo(jetX+side*3,309,landing,324,landing,350);});
      for(let i=0;i<5;i++){
        const f=(t*1.05+i*.2)%1,u=1-f;
        const x=u*u*u*jetX+3*u*u*f*(jetX+side*3)+3*u*f*f*landing+f*f*f*landing;
        const y=u*u*u*jetY+3*u*u*f*309+3*u*f*f*324+f*f*f*350;
        ctx.globalAlpha=env*.92;ctx.fillStyle='#e3f7f6';ctx.beginPath();ctx.arc(x,y,.9,0,Math.PI*2);ctx.fill();
      }
    }
    // A small overflow from each lip and traveling ripple rings in the pool.
    ctx.globalAlpha=env*.85;
    for(let side of [-1,1]){
      const x=336+side*23;
      stroke('#a4d5e0',1,c=>{c.moveTo(x,353);c.quadraticCurveTo(x+side*1,379,x+side*3,403);});
      for(let i=0;i<3;i++){const f=(t*.9+i/3)%1;ctx.globalAlpha=env*.8*Math.sin(f*Math.PI);ctx.fillStyle='#e9ffff';ctx.beginPath();ctx.arc(x+side*3*f,353+50*f*f,.8,0,7);ctx.fill();}
    }
    for(let k=0;k<4;k++){
      const p=(t*.72+k*.25)%1;
      ctx.globalAlpha=env*Math.sin(p*Math.PI)*.9;
      stroke(k%2?'#dceab2':'#b8e3df',1.1,c=>{c.ellipse(336,412,8+p*47,1+p*2.7,0,0,Math.PI*2);});
    }
    ctx.restore();
  }
  function moroccanFlag(t,env){
    ctx.save();ctx.globalAlpha=env;
    // Restore the roof only beneath the original drooping fabric; leave its pole intact.
    ctx.save();ctx.beginPath();ctx.rect(748,465,28,49);ctx.clip();
    source(ctx,775,465,28,49,748,465,28,49);
    ctx.restore();
    // The unfurled cloth is red with Morocco's green interlaced pentagram.
    const x0=748,y0=466,w=43,h=27;
    const wave=x=>Math.sin(t*4.2-x*.22)*3.1*(x/w);
    const top=x=>y0+wave(x), bottom=x=>y0+h+wave(x)+Math.sin(t*3.1-x*.26)*1.3*(x/w);
    for(let x=0;x<w;x+=1){
      const f=(Math.sin(t*4.2-x*.22)+1)/2;
      ctx.fillStyle='rgb('+Math.round(174+56*f)+','+Math.round(29+12*f)+','+Math.round(25+8*f)+')';
      ctx.fillRect(x0+x,top(x),1.2,bottom(x)-top(x));
    }
    stroke('#65291f',.75,c=>{c.moveTo(x0,top(0));for(let x=1;x<=w;x++)c.lineTo(x0+x,top(x));for(let x=w;x>=0;x--)c.lineTo(x0+x,bottom(x));c.closePath();});
    // A five-pointed green star rendered in the same moving cloth coordinates.
    const cx=21.5,cy=13.2,r=7.1,pts=[];
    for(let k=0;k<5;k++){const a=-Math.PI/2+k*2*Math.PI/5;const xx=cx+r*Math.cos(a),yy=cy+r*Math.sin(a);pts.push([x0+xx,y0+yy+wave(xx)]);}
    stroke('#124f32',1.8,c=>{c.moveTo(...pts[0]);for(let k of [2,4,1,3,0])c.lineTo(...pts[k]);});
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
    ctx.fillStyle='#49392d';ctx.beginPath();ctx.ellipse(-.23,-18.05,1.65,1.05,-.2,0,Math.PI*2);ctx.fill();
    ctx.restore();
  }
  function life(t,env){
    // Entrances and departures are legible at actual homepage scale.
    // The cinema steps and theatre doorways supply the perspective.
    const p=smooth((t-.05)/4.3), q=smooth((t-.18)/4.1);
    const presence=env*Math.min(1,smooth(t/.35),smooth((4.8-t)/.5));
    // Two moviegoers exit the auditorium; a third heads up the steps.
    walker(246-p*53,691+p*23,1.28+p*.28,t,-1,'#36596b',presence);
    walker(278-p*38,691+p*26,1.21+p*.26,t+.28,-1,'#ae694d',presence);
    walker(354-p*43,715-p*32,1.72-p*.46,t+.62,-1,'#665a48',presence);
    // The theatre has its own direction of travel, not a mirrored duplicate.
    walker(686-p*41,687+p*25,1.16+p*.31,t+.13,-1,'#78674c',presence);
    walker(767+q*48,684+q*29,1.15+q*.35,t+.51,1,'#953d34',presence);
    walker(862-q*53,712-q*27,1.65-q*.38,t+.92,-1,'#4e625b',presence);
    // Small guests inside the café terrace, scaled to the existing windows.
    walker(731+q*22,374,.73,t,1,'#b19163',presence*.88);
    walker(786-q*13,374,.66,t+.4,-1,'#586e68',presence*.82);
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
      patches.forEach(p=>warp(p,t,env));water(t,env);moroccanFlag(t,env);posters(t,env);life(t,env);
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
  artSource.addEventListener('load',initial);
  img.addEventListener('load',initial);
  figure.addEventListener('pointerenter',play,{passive:true});
  figure.addEventListener('pointerdown',play,{passive:true});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  reduce.addEventListener?.('change',()=>{if(reduce.matches)stop();else{played=false;initial();}});
  initial();
})();
