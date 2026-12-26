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
    maxWidth:'none', maxHeight:'none', zIndex:'2', direction:'ltr'
  });
  const ctx = canvas.getContext('2d', {alpha:true});
  if (!ctx) return;
  // Preserve the image's layout, alt text, native responsive sources and crop.
  if (getComputedStyle(figure).position === 'static') figure.style.position='relative';
  const daylight=document.createElement('canvas');daylight.className='landmark-daylight-layer';
  daylight.setAttribute('aria-hidden','true');
  Object.assign(daylight.style,{position:'absolute',pointerEvents:'none',display:'block',opacity:'0',maxWidth:'none',maxHeight:'none',zIndex:'1',direction:'ltr'});
  const dc=daylight.getContext('2d',{alpha:false,willReadFrequently:true});
  figure.append(daylight);figure.append(canvas);
  const W=1000,H=750;
  const artSource=new Image();
  let requestedSource='';
  artSource.decoding='async';
  let sx=1,sy=1,visible=false,raf=0,last=0,elapsed=0,ready=false,paused=reduce.matches,compact=false;
  let tonedReady=false,tonedURL='',toneKey='',toneRevision=0,light={warm:0,night:0};
  const sky=window.GuelizSky;let sceneSky=sky?.model();
  const skyMask=document.createElement('canvas'),skyPaint=document.createElement('canvas');
  const mc=skyMask.getContext('2d'),pc=skyPaint.getContext('2d');
  const caption=figure.querySelector('.landmark-sky-caption');
  const patches = [
    // Café and theater fronds use the same wind profile; their trunks remain fixed.
    [57,77,108,74,3.3,.15], [12,122,89,87,2.8,1.9],
    [503,1,297,207,4.0,.7], [817,76,176,139,4.0,1.6],
    [411,422,161,119,4.0,2.8], [832,441,164,132,4.0,1.6]
  ].map(p => {
    const buffer=document.createElement('canvas');
    return {p,buffer,c:buffer.getContext('2d')};
  });
  const smooth=x=>Math.min(1,Math.max(0,x));
  // Solar altitude at Marrakech, derived from the UTC instant and local longitude.
  // Absolute time makes this independent of the visitor's time zone, DST and Ramadan.
  // The NOAA approximation is sufficient for a soft illustrative transition, not a timetable.
  function solarLight(now=new Date()) {
    const rad=Math.PI/180,year=now.getUTCFullYear();
    const day=(now-Date.UTC(year,0,1))/86400000+1;
    const gamma=2*Math.PI/365*(day-.5);
    const eq=229.18*(.000075+.001868*Math.cos(gamma)-.032077*Math.sin(gamma)-.014615*Math.cos(2*gamma)-.040849*Math.sin(2*gamma));
    const dec=.006918-.399912*Math.cos(gamma)+.070257*Math.sin(gamma)-.006758*Math.cos(2*gamma)+.000907*Math.sin(2*gamma)-.002697*Math.cos(3*gamma)+.00148*Math.sin(3*gamma);
    const minutes=now.getUTCHours()*60+now.getUTCMinutes()+now.getUTCSeconds()/60;
    const angle=((minutes+eq+4*(-8.009)+1440)%1440/4-180)*rad,lat=31.635*rad;
    const altitude=sceneSky?.altitude ?? Math.asin(Math.sin(lat)*Math.sin(dec)+Math.cos(lat)*Math.cos(dec)*Math.cos(angle))/rad;
    const ease=x=>{x=smooth(x);return x*x*(3-2*x);};
    const night=ease((1-altitude)/9),warm=ease((15-altitude)/12)*(1-night);
    return {warm:Math.round(warm*24)/24,night:Math.round(night*24)/24};
  }
  // Precisely aligned panes, entry doors, sign and existing hanging-lamp illumination.
  // These are illustrative lighting accents, not a claim that a venue is open.
  const panes=[
    [306,150,405,198,.68], // Majorelle's golden window
    [679,207,713,244,.8],[770,203,804,242,.85],[871,202,903,241,.82],
    [705,340,725,382,.72],[749,340,767,381,.8],[778,338,793,382,.9],
    [810,340,829,381,.7],[186,653,245,688,.65],[286,654,350,687,.66],
    [680,577,709,624,.85],[735,577,760,624,.85],[785,577,810,624,.85],
    [680,648,709,695,.9],[735,648,760,694,.9],[785,648,810,694,.9],
    [589,588,604,625,.65],[589,651,604,684,.65],[937,585,951,623,.65]
  ];
  function paneGlow(x,y){
    let glow=0;
    for(const [x0,y0,x1,y1,v] of panes){if(x<x0-2||x>x1+2||y<y0-2||y>y1+2)continue;
      glow=Math.max(glow,v*smooth((x-x0+2)/4)*smooth((x1-x+2)/4)*smooth((y-y0+2)/4)*smooth((y1-y+2)/4));}
    return glow;
  }
  function tone(url) {
    sceneSky=sky?.model();light=solarLight();
    sky?.caption(caption,sceneSky);
    const skyKey=sceneSky?JSON.stringify([sceneSky.w?.observedAt,sceneSky.w?.cloud,sceneSky.w?.rain,sceneSky.w?.obscured,sceneSky.seasonal,sceneSky.dark,sceneSky.stars,Math.round((sceneSky.sun?.azimuth||0)*35),Math.round((sceneSky.sun?.altitude||0)*35),Math.round((sceneSky.moon?.azimuth||0)*35),Math.round((sceneSky.moon?.altitude||0)*35),Math.round((sceneSky.phase?.fraction||0)*100),Math.round((sceneSky.phase?.angle||0)*22)]):'';
    const key=url+'|'+light.warm+'|'+light.night+'|'+skyKey;
    if(!dc||toneKey===key&&tonedReady)return false;
    toneKey=key;tonedURL=url;tonedReady=false;
    daylight.width=artSource.naturalWidth;daylight.height=artSource.naturalHeight;
    try{
      dc.drawImage(artSource,0,0);
      const dw=daylight.width,dh=daylight.height,data=dc.getImageData(0,0,dw,dh),d=data.data;
      const warm=light.warm,night=light.night,lit=night+.34*warm;
      skyMask.width=skyPaint.width=dw;skyMask.height=skyPaint.height=dh;
      const maskData=mc.createImageData(dw,dh),md=maskData.data;
      const overcast=Math.max(0,(sceneSky?.w?.cloud||0)-.35)*.8,wet=sceneSky?.w?.rain||0;
      const grade=warm>0||night>0;
      for(let y=0;y<dh;y++){
        const ly=y/dh*H;
        const v=smooth(ly/13)*smooth((203-ly)/73);
        const theatreSky=smooth((ly-425)/27)*smooth((591-ly)/75);
        const paperY=smooth(ly/25)*smooth((H-ly)/34);
        // A warm band near the horizon is more natural than an orange filter.
        const horizon=smooth(ly/190);
        for(let x=0;x<dw;x++){
          const lx=x/dw*W,idx=(y*dw+x)*4;
          const r=d[idx],g=d[idx+1],b=d[idx+2],lo=Math.min(r,g,b),hi=Math.max(r,g,b);
          const edge=smooth(lx/95)*smooth((1000-lx)/95);
          const theatreEdge=smooth((lx-465)/98)*smooth((1000-lx)/85);
          const mask=Math.max(v*edge,theatreSky*theatreEdge)*smooth((lo-230)/22)*smooth((22-(hi-lo))/15);
          const sky=.74*mask;
          md[idx+3]=Math.round(255*mask);
          const lift=c=>c+(255-c)*.065;
          let R=lift(r)*(1-sky)+177*sky,G=lift(g)*(1-sky)+221*sky,B=lift(b)*(1-sky)+245*sky;
          // Overcast daylight reduces blue saturation; buildings stay readable.
          const cool=(overcast+.18*wet)*(1-night)*mask;
          R=R*(1-cool)+172*cool;G=G*(1-cool)+187*cool;B=B*(1-cool)+195*cool;
          if(grade){
            // Fade to the original paper margins; nothing outside the artwork changes.
            const paper=smooth(lx/27)*smooth((W-lx)/27)*paperY;
            const white=smooth((lo-216)/30)*smooth((24-(hi-lo))/16);
            const scene=paper*(1-white*.94),ink=smooth((hi-16)/65);
            const lum=(r+g+b)/3;
            const w=warm*.18*scene,n=night*.56*scene;
            R=R*(1-w)+Math.min(255,R*1.04+19*ink)*w;
            G=G*(1-w)+(G*.93+10*ink)*w;
            B=B*(1-w)+(B*.77+6*ink)*w;
            R=R*(1-n)+(R*.45+lum*.10+12*ink)*n;
            G=G*(1-n)+(G*.55+lum*.08+17*ink)*n;
            B=B*(1-n)+(B*.75+lum*.12+27*ink)*n;
            const sw=warm*.87*mask,sn=night*.94*mask;
            R=R*(1-sw)+(247+7*horizon)*sw;G=G*(1-sw)+(181+42*horizon)*sw;B=B*(1-sw)+(141+48*horizon)*sw;
            R=R*(1-sn)+(34+32*horizon)*sn;G=G*(1-sn)+(62+30*horizon)*sn;B=B*(1-sn)+(108+32*horizon)*sn;
            // Keep the architecture and mullions visible: only midtones receive light.
            const window=paneGlow(lx,ly)*lit*smooth((hi-24)/60);
            const lamp=lit*.24*Math.max(0,1-Math.hypot((lx-214)/28,(ly-552)/48),1-Math.hypot((lx-303)/28,(ly-552)/48),1-Math.hypot((lx-786)/73,(ly-367)/45))*ink*(1-white);
            const blueSign=lx>131&&lx<402&&ly>443&&ly<483&&b>r*1.3&&b>g*1.12?smooth((b-75)/90)*lit*.78:0;
            const gold=Math.min(.92,window+lamp);
            R=R*(1-gold)+247*gold;G=G*(1-gold)+177*gold;B=B*(1-gold)+89*gold;
            R=R*(1-blueSign)+118*blueSign;G=G*(1-blueSign)+208*blueSign;B=B*(1-blueSign)+255*blueSign;
          }
          d[idx]=R;d[idx+1]=G;d[idx+2]=B;
        }
      }
      dc.putImageData(data,0,0);
      if(sky&&sceneSky){
        mc.putImageData(maskData,0,0);pc.setTransform(dw/W,0,0,dh/H,0,0);pc.clearRect(0,0,W,H);
        sky.paintSky(pc,sceneSky,W,H);pc.setTransform(1,0,0,1,0,0);pc.globalCompositeOperation='destination-in';pc.drawImage(skyMask,0,0);pc.globalCompositeOperation='source-over';dc.drawImage(skyPaint,0,0);
        dc.save();dc.setTransform(dw/W,0,0,dh/H,0,0);sky.lights(dc,sceneSky);dc.restore();
      }
      tonedReady=true;toneRevision++;daylight.style.opacity='1';
    }catch(e){daylight.style.opacity='0';tonedReady=false;}
    return tonedReady;
  }
  function fit() {
    if (!img.complete || !img.naturalWidth) return;
    const url=img.currentSrc||img.src;
    if(url!==requestedSource){ready=false;stop();tonedReady=false;daylight.style.opacity='0';requestedSource=url;artSource.src=url;}
    if(!artSource.complete||!artSource.naturalWidth)return;
    const i=img.getBoundingClientRect(), f=figure.getBoundingClientRect();
    const aspect=artSource.naturalWidth/artSource.naturalHeight;
    const w=Math.min(i.width,i.height*aspect), h=w/aspect;
    compact=w<420;
    // The approved CSS places the object at center bottom.
    canvas.style.left=(i.left-f.left+(i.width-w)/2)+'px';
    canvas.style.top=(i.top-f.top+i.height-h)+'px';
    canvas.style.width=w+'px'; canvas.style.height=h+'px';
    for(const k of ['left','top','width','height'])daylight.style[k]=canvas.style[k];
    tone(url);
    canvas.width=artSource.naturalWidth;canvas.height=artSource.naturalHeight;
    sx=canvas.width/W;sy=canvas.height/H;
    for(const patch of patches){const {p,buffer}=patch;if(p[0]===503||p[0]===817){prepareCrown(patch);}else{buffer.width=Math.ceil(p[2]*sx);buffer.height=Math.ceil(p[3]*sy);}}
    ready=w>0&&h>0;
  }
  function source(c,x,y,w,h,dx,dy,dw,dh) {
    c.drawImage(tonedReady?daylight:artSource,x*sx,y*sy,w*sx,h*sy,dx,dy,dw,dh);
  }
  function prepareCrown(patch) {
    // Smooth inverse deformation of the actual ink. No moving strips or chopped
    // rectangles: each point bends with a continuous field rooted in the crown.
    const [x,y,w,h]=patch.p,large=x===503;
    const px=Math.round(x*sx),py=Math.round(y*sy);
    const bw=Math.min(artSource.naturalWidth-px,Math.round(w*sx));
    const bh=Math.min(artSource.naturalHeight-py,Math.round(h*sy));
    if(patch.field?.url===requestedSource&&patch.field?.toneRevision===toneRevision&&patch.field?.bw===bw&&patch.field?.bh===bh)return;
    const c=patch.c;
    try{
      patch.buffer.width=bw;patch.buffer.height=bh;
      c.setTransform(1,0,0,1,0,0);
      c.drawImage(tonedReady?daylight:artSource,px,py,bw,bh,0,0,bw,bh);
      const original=c.getImageData(0,0,bw,bh),out=c.createImageData(bw,bh);
      const coefficients=new Float32Array(bw*bh*4),active=[];
      const cx=large?651:936,cy=large?142:170;
      const ease=n=>{n=smooth(n);return n*n*(3-2*n);};
      for(let j=0;j<bh;j++){
        const Y=(py+j)/sy;
        for(let i=0;i<bw;i++){
          const X=(px+i)/sx,dx=X-cx,dy=Y-cy,dist=Math.hypot(dx,dy);
          const edge=ease(i/(sx*14))*ease((bw-1-i)/(sx*14))*ease(j/(sy*9))*ease((bh-1-j)/(sy*13));
          if(edge<.001)continue;
          // The trunk and surrounding architecture must never move. Fronds
          // above the roofline bend; leave the part crossing the façade fixed.
          const trunk=1-ease((Y-cy+14)/22)*(1-ease((Math.abs(dx)-12)/17));
          const roofY=large?150-(X-651)*.135:135+(X-936)*.06;
          const building=large&&X<643?1:1-ease((Y-roofY+6)/24);
          const foliage=edge*trunk*building*ease(dist/43);
          if(foliage<.002)continue;
          const angle=Math.atan2(dy,dx);
          const phase=(large?.65:1.55)+.42*Math.sin(angle*3)+.21*Math.cos(angle*5);
          const amp=(large?.025:.031)*foliage;
          // Leaf tips arc by a few pixels while the crown remains anchored.
          const u=-dy*amp*sx,v=dx*amp*sy,k=j*bw+i,at=k*4;
          coefficients[at]=u*Math.cos(phase);coefficients[at+1]=u*Math.sin(phase);
          coefficients[at+2]=v*Math.cos(phase);coefficients[at+3]=v*Math.sin(phase);
          active.push(k);
        }
      }
      patch.field={url:requestedSource,toneRevision,bw,bh,px,py,original,out,coefficients,active};
    }catch(e){patch.field=null;}
  }
  function swayCrown(patch,t,env){
    prepareCrown(patch);
    const f=patch.field;if(!f)return; // static is safer than imperfect movement
    const {bw,bh,px,py,original,out,coefficients,active}=f,d=original.data,o=out.data;
    const sn=Math.sin(t*.92)*env,cs=Math.cos(t*.92)*env;
    o.set(d);
    for(let n=0;n<active.length;n++){
      const k=active[n],at=k*4,x=k%bw,y=(k/bw)|0;
      const ix=Math.max(0,Math.min(bw-1.001,x-coefficients[at]*sn-coefficients[at+1]*cs));
      const iy=Math.max(0,Math.min(bh-1.001,y-coefficients[at+2]*sn-coefficients[at+3]*cs));
      const x0=ix|0,y0=iy|0,fx=ix-x0,fy=iy-y0;
      const a=(y0*bw+x0)*4,b=a+4,c=a+bw*4,e=c+4;
      for(let ch=0;ch<3;ch++)o[at+ch]=(d[a+ch]*(1-fx)+d[b+ch]*fx)*(1-fy)+(d[c+ch]*(1-fx)+d[e+ch]*fx)*fy;
    }
    patch.c.putImageData(out,0,0);
    ctx.drawImage(patch.buffer,px/sx,py/sy,bw/sx,bh/sy);
  }
  function warp(patch,t,env) {
    const {p,buffer,c}=patch,[x,y,w,h,amp,phase]=p;
    if(x===503||x===817){swayCrown(patch,t,env);return;}
    const bw=buffer.width,bh=buffer.height,flag=x===744;
    c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,bw,bh);
    c.setTransform(bw/w,0,0,bh/h,0,0);
    // Fine strips bend the original ink, instead of rotating a rectangular cutout.
    const strip=compact?4:2;
    for(let row=0;row<h;row+=strip){
      const sh=Math.min(strip,h-row);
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
    ctx.globalAlpha=env*.48;ctx.fillStyle='#267db4';ctx.fillRect(194,397,278,25);
    for(let i=0;i<8;i++){
      const n=(t*.42+i/8)%1,x=220+i*29;
      ctx.globalAlpha=env*Math.sin(n*Math.PI)*.78;
      stroke(i%2?'#d6eeff':'#8ed5ff',1,c=>{c.moveTo(x-3+n*5,406+Math.sin(i)*5);c.quadraticCurveTo(x+7+n*7,403+Math.sin(i)*5,x+15+n*6,406+Math.sin(i)*5);});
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
      stroke(k%2?'#d6efff':'#a2dcff',1.1,c=>{c.ellipse(336,412,8+p*47,1+p*2.7,0,0,Math.PI*2);});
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
  function gardenBirds(t,env){
    // A few hand-inked little birds above the garden, with articulated wings.
    const birds=[[0,19,1,'#227a79','#d5aa51'],[4.2,21,.78,'#336e91','#d8af66'],[9.9,23,.9,'#49685a','#ba7848']];
    for(const [offset,period,scale,body,breast] of birds){
      const p=((t+offset)%period)/period, x=43+p*428;
      const y=49+Math.sin(p*Math.PI*2+offset)*15+Math.sin(t*.85+offset)*4;
      const flap=Math.sin(t*7.9+offset*1.7), wing=flap*4.6;
      ctx.save();ctx.globalAlpha=env*Math.min(1,p*12,(1-p)*12);ctx.translate(x,y);ctx.scale(scale,scale);
      // Long tail, feathered wings, compact body and beak.
      ctx.strokeStyle='#3c4336';ctx.lineWidth=.52;ctx.lineJoin='round';
      ctx.fillStyle=body;ctx.beginPath();ctx.moveTo(-2,1);ctx.lineTo(-8,3);ctx.lineTo(-5,-1);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.fillStyle=breast;ctx.beginPath();ctx.ellipse(0,0,3.8,1.9,-.08,0,Math.PI*2);ctx.fill();ctx.stroke();
      ctx.fillStyle=body;ctx.beginPath();ctx.moveTo(-1,-.2);ctx.quadraticCurveTo(-3,-3-wing,-4,-7-wing);ctx.quadraticCurveTo(2,-5-wing,3,-1);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.fillStyle=body;ctx.beginPath();ctx.moveTo(-1,.35);ctx.quadraticCurveTo(-3,2+wing,-5,5+wing);ctx.quadraticCurveTo(0,5+wing,3,1);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.fillStyle=body;ctx.beginPath();ctx.arc(3.2,-.7,1.45,0,Math.PI*2);ctx.fill();ctx.stroke();
      ctx.fillStyle='#c9a664';ctx.beginPath();ctx.moveTo(4.3,-1);ctx.lineTo(6,-.5);ctx.lineTo(4.4,.15);ctx.closePath();ctx.fill();
      ctx.restore();
    }
  }
  function cafeDoor(t,env){
    // The existing glass door under the Grand Café sign swings inward when guests arrive.
    const phase=t%9.4;
    const opened=Math.max(smooth((phase-.8)/.45)*(1-smooth((phase-4.9)/.65)),smooth((phase-6.5)/.5)*(1-smooth((phase-8.8)/.6)));
    const x=779,y=338,w=15,h=44;
    ctx.save();ctx.globalAlpha=env;ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
    ctx.fillStyle='#2f2c26';ctx.fillRect(x,y,w,h);
    ctx.fillStyle='#403a31';ctx.fillRect(x+4,y+2,w-5,h-2);
    stroke('#71604b',.7,c=>{c.moveTo(x+10,y+5);c.lineTo(x+10,y+h);});
    const doorWidth=w*(1-.79*opened);
    source(ctx,x,y,w,h,x,y,doorWidth,h);
    stroke('#554536',.7,c=>{c.moveTo(x+doorWidth,y+1);c.lineTo(x+doorWidth,y+h);});
    ctx.restore();
    // The doorman wears a dark jacket with a white shirt and reaches for the door.
    ctx.save();ctx.globalAlpha=env;ctx.translate(773.5,382.4);ctx.scale(1.80,1.80);
    ctx.fillStyle='rgba(68,53,35,.18)';ctx.beginPath();ctx.ellipse(0,1,4,1,0,0,Math.PI*2);ctx.fill();
    stroke('#35312a',1.15,c=>{c.moveTo(-1,-7);c.lineTo(-2,0);c.moveTo(1,-7);c.lineTo(2,0);});
    ctx.fillStyle='#34423c';ctx.strokeStyle='#382e27';ctx.lineWidth=.5;
    ctx.beginPath();ctx.moveTo(-2.3,-14);ctx.lineTo(2.2,-14);ctx.lineTo(2,-6.5);ctx.lineTo(-2,-6.5);ctx.closePath();ctx.fill();ctx.stroke();
    ctx.fillStyle='#e7e2d2';ctx.beginPath();ctx.moveTo(-.9,-14);ctx.lineTo(.9,-14);ctx.lineTo(0,-10);ctx.closePath();ctx.fill();
    stroke('#423c32',.85,c=>{c.moveTo(2,-13);c.lineTo(4+3.6*opened,-11-1.6*opened);c.lineTo(5.5+4*opened,-10-1.8*opened);c.moveTo(-2,-13);c.lineTo(-3,-8);});
    ctx.fillStyle='#b88d65';ctx.beginPath();ctx.ellipse(0,-17,1.75,2.05,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle='#40382a';ctx.beginPath();ctx.ellipse(0,-18.3,1.7,.75,0,0,Math.PI*2);ctx.fill();
    ctx.restore();
  }
  const frames=[[199,584,28,37],[245,584,26,37],[291,584,27,37]];
  function posters(t,env) {
    // All three original movie illustrations cycle through their existing frames.
    const period=5.1;
    for(let i=0;i<frames.length;i++) {
      const [x,y,w,h]=frames[i],cycle=(t+i*.38)/period;
      const n=Math.floor(cycle),phase=(cycle-n)*period;
      const p=smooth((phase-4.1)/.85),q=p*p*(3-2*p);
      const current=frames[(i+n)%frames.length],next=frames[(i+n+1)%frames.length];
      ctx.save();ctx.globalAlpha=env;ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
      source(ctx,...current,x,y-h*q,w,h);
      source(ctx,...next,x,y+h*(1-q),w,h);
      ctx.restore();
    }
  }
  function walker(x,y,scale,phase,dir,coat,env,kind='adult',performance=null) {
    ctx.save();ctx.translate(x,y);ctx.scale(scale*dir,scale);
    ctx.globalAlpha=env;ctx.fillStyle='rgba(72,52,32,.16)';ctx.beginPath();ctx.ellipse(0,1,4,1.1,0,0,Math.PI*2);ctx.fill();
    const photo=kind==='photo',pose=kind==='pose',stroller=kind==='stroller',dress=kind==='dress'||pose||stroller;
    const step=(photo||pose)&&!performance?.walking?0:Math.sin(phase*8),bob=Math.abs(step)*.65;
    ctx.translate(0,-bob);
    // Walking legs, shaded clothes, distinct heads and accessories.
    const stance=performance&&!performance.walking?1.05:0;
    stroke('#45392e',1.25,c=>{c.moveTo(0,-7);c.lineTo(step*2.7+stance,-3);c.lineTo(step*3.4+stance,0);c.moveTo(0,-7);c.lineTo(-step*2.5-stance,-3);c.lineTo(-step*3.2-stance,0);});
    ctx.fillStyle=coat;ctx.strokeStyle='#4d4034';ctx.lineWidth=.55;
    ctx.beginPath();ctx.moveTo(-2.2,-14);ctx.quadraticCurveTo(0,-15,2.1,-13.6);ctx.lineTo(dress?3.2:1.7,dress?-4.5:-6.5);ctx.lineTo(dress?-3.2:-1.6,dress?-4.5:-6.5);ctx.closePath();ctx.fill();ctx.stroke();
    if(stroller){
      stroke('#544231',.8,c=>{c.moveTo(1.3,-13);c.lineTo(3,-10);c.lineTo(6,-10);c.moveTo(-1.7,-13);c.lineTo(-2.1,-9);});
    }else if(photo){
      const raising=performance?performance.camera:.5+.5*Math.sin(phase*.9);
      if(performance){
        const hand=-9.2-raising*6;
        stroke('#544231',.8,c=>{c.moveTo(1.5,-13);c.lineTo(3.9,hand+1);c.lineTo(5.5,hand);c.moveTo(-1.4,-12.5);c.lineTo(2.6,hand+.8);});
        ctx.fillStyle='#353b39';ctx.fillRect(4,hand-1.6,3.8,2.5);
        ctx.fillStyle=performance.click?'#f8e6bf':'#7fa4a8';ctx.fillRect(6.6,hand-1.2,1.1,1.3);
      }else{
        stroke('#544231',.8,c=>{c.moveTo(1.5,-13);c.lineTo(4,-11-raising*4);c.lineTo(5.5,-12-raising*4);c.moveTo(-1.4,-12.5);c.lineTo(2.5,-12.5-raising*3);});
        ctx.fillStyle='#353b39';ctx.fillRect(4,-13.8-raising*4,3.8,2.5);
        ctx.fillStyle='#7fa4a8';ctx.fillRect(6.6,-13.4-raising*4,1.1,1.3);
      }
    }else if(pose){
      // A posed portrait: grounded feet and a subtle adjustment of the free hand.
      const pointing=performance?.guide||0;
      stroke('#544231',.8,c=>{c.moveTo(-1.7,-13);c.lineTo(-2.8-step*1.1,-8.4);c.moveTo(1.7,-13);c.lineTo(3+2*pointing+step*1.2,-10.8-2.6*pointing);c.lineTo(1.7+5*pointing,-8.5-4.8*pointing);});
    }else{
      stroke('#544231',.8,c=>{c.moveTo(-1.7,-13);c.lineTo(-2.7-step*1.2,-8.7);c.moveTo(1.8,-13);c.lineTo(2.6+step*1.3,-9);});
    }
    ctx.fillStyle='#bd986d';ctx.beginPath();ctx.ellipse(0,-17,1.8,2.15,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle='#49392d';ctx.beginPath();ctx.ellipse(-.23,-18.05,1.65,1.05,-.2,0,Math.PI*2);ctx.fill();
    if(dress){ctx.fillStyle='#715043';ctx.beginPath();ctx.ellipse(-1.1,-16.2,.95,2.9,-.35,0,Math.PI*2);ctx.fill();}
    if(kind==='hat'||photo){
      ctx.fillStyle='#bba274';ctx.beginPath();ctx.ellipse(0,-18.4,2.3,.62,0,0,Math.PI*2);ctx.fill();ctx.fillRect(-1.25,-20,2.5,1.6);
    }
    if(kind==='backpack'){ctx.fillStyle='#605c4b';ctx.strokeStyle='#403b2e';ctx.beginPath();ctx.rect(-3.7,-13.3,2.3,5.5);ctx.fill();ctx.stroke();}
    if(stroller){
      // A tiny stroller ahead of its walking parent, wheels turning with the gait.
      ctx.translate(0,bob);
      stroke('#52483c',.85,c=>{c.moveTo(5.5,-10);c.lineTo(8,-5);c.lineTo(13,-2);c.moveTo(8,-5);c.lineTo(6.4,-2);c.moveTo(6.4,-2);c.lineTo(13,-2);});
      ctx.fillStyle='#687c77';ctx.strokeStyle='#49463a';ctx.lineWidth=.6;
      ctx.beginPath();ctx.moveTo(7,-7.3);ctx.quadraticCurveTo(10.2,-11.2,13,-7.4);ctx.lineTo(13,-4.8);ctx.lineTo(7,-4.8);ctx.closePath();ctx.fill();ctx.stroke();
      for(const wx of [6.8,12.7]){ctx.fillStyle='#3d3d35';ctx.beginPath();ctx.arc(wx,-.9,1.2,0,Math.PI*2);ctx.fill();stroke('#a79a7f',.38,c=>{c.moveTo(wx-.75*Math.cos(phase*8),-.9-.75*Math.sin(phase*8));c.lineTo(wx+.75*Math.cos(phase*8),-.9+.75*Math.sin(phase*8));});}
    }
    ctx.restore();
  }
  // Every route begins and ends beyond an occluding edge, doorway or image boundary.
  // This preserves opaque walkers instead of making them dissolve on the pavement.
  // Calibrate human sizes against drawn doors, planters and local depth.
  const routes=[
    // Cinema arrivals and departures through the columned auditorium entrance.
    ['cinema',[[82,684,1.48],[161,686,1.54],[254,694,1.79],[350,711,2.32],[452,720,2.60]],11.4,.4,'#36596b','backpack'],
    ['cinema',[[452,720,2.60],[353,711,2.32],[262,696,1.85],[164,687,1.57],[82,685,1.51]],11.7,3.8,'#ae694d','dress'],
    ['cinema',[[80,683,1.48],[161,685,1.51],[275,694,1.79],[350,711,2.32],[455,721,2.60]],12.1,7.1,'#665a48','hat'],
    // Théâtre entrances, with the stone jambs occluding the walkers at both ends.
    ['theatre',[[609,685,1.83],[674,688,1.91],[746,698,2.16],[801,711,2.49],[871,715,2.59]],12.5,2.1,'#78674c','hat'],
    ['theatre',[[870,716,2.62],[802,707,2.39],[746,697,2.14],[674,685,1.83],[609,683,1.83]],12.2,6.6,'#953d34','dress'],
    ['theatre',[[609,685,1.83],[677,691,1.98],[746,700,2.21],[809,711,2.49],[871,716,2.62]],13.2,9.3,'#4e625b','backpack'],
    // A continuous pedestrian promenade across both bottom scenes; genuine off-canvas exits.
    ['street',[[-48,719,2.53],[1050,719,2.53]],35,8.2,'#aa795b','stroller'],
    ['street',[[1040,724,2.67],[-45,724,2.67]],32,17,'#5b7467','adult'],
    ['street',[[1056,724,1.55],[-29,724,1.55]],32,17,'#b67b50','child'],
    ['street',[[-44,721,2.59],[1050,721,2.59]],37,22.0,'#805f51','dress'],
    ['street',[[1050,716,2.45],[-45,716,2.45]],36,4.7,'#52707a','hat'],
    // Café entrance has a backplane behind the theatre dome and front planters.
    // Entrance figures are scaled to the actual 44-unit doorway; forefront figures are taller still.
    ['cafeDoor',[[1032,429,2.88],[917,429,2.88],[843,426,2.81],[809,391,2.00],[790,382,1.79],[755,380,1.74]],14.8,1.6,'#b19163','adult'],
    ['cafeDoor',[[753,380,1.74],[790,382,1.79],[809,392,2.02],[842,426,2.81],[918,429,2.88],[1032,429,2.88]],14.8,8.8,'#586e68','dress'],
    ['cafeFront',[[799,428,2.88],[1034,428,2.88]],12.1,2.1,'#9b7955','hat'],
    ['cafeFront',[[1035,432,3.08],[798,432,3.08]],13.4,6.3,'#486e66','dress'],
    ['cafeFront',[[799,430,2.98],[1034,430,2.98]],13.7,9.5,'#8e5b45','backpack'],
    // The café's left terrace is a separate visible sidewalk between the garden
    // foliage and the big palm. Walkers emerge from behind the leafy planter
    // and leave behind the palm trunk, not across the fountain or dome.
    ['cafeLeft',[[482,409,2.18],[509,428,2.88],[554,433,3.06],[596,433,3.06],[637,415,2.40]],12.8,1.5,'#526e72','adult'],
    ['cafeLeft',[[638,415,2.40],[596,426,2.80],[554,427,2.84],[512,426,2.80],[481,408,2.18]],13.6,6.2,'#aa7854','dress'],
  ];
  // Geometry is in the approved sketch's 1000x750 coordinate system.
  // Behind-the-building clipping is based on actual visual jambs, the café's
  // foreground dome, and the canvas edges; crossing figures stay fully opaque.
  function clipScene(scene){
    ctx.beginPath();
    if(scene==='cinema'){ctx.rect(109,631,308,91);ctx.clip();return;}
    if(scene==='theatre'){ctx.rect(650,623,177,96);ctx.clip();return;}
    if(scene==='cafeFront'){ctx.rect(832,355,168,81);ctx.clip();return;}
    if(scene==='cafeLeft'){
      // Trace the foreground garden's foliage/planter edge and the left edge
      // of the café palm. Lower edge follows the pavement above the cinema.
      ctx.moveTo(511,350);ctx.lineTo(506,375);ctx.lineTo(498,401);ctx.lineTo(505,418);
      ctx.lineTo(507,437);ctx.lineTo(615,437);ctx.lineTo(616,420);
      ctx.lineTo(625,385);ctx.lineTo(629,375);ctx.lineTo(636,350);ctx.closePath();ctx.clip();return;
    }
    if(scene==='garden'){ctx.rect(138,342,66,50);ctx.clip();return;}
    if(scene==='cafeDoor'){
      ctx.rect(778,325,222,110);ctx.clip();ctx.beginPath();ctx.rect(0,0,W,H);
      // The theatre dome lies in front of the café; restore it by excluding its silhouette.
      ctx.moveTo(659,436);ctx.quadraticCurveTo(673,383,748,380);
      ctx.quadraticCurveTo(802,377,829,436);ctx.closePath();
      ctx.clip('evenodd');return;
    }
    ctx.rect(0,0,W,H);ctx.clip();
  }
  function positionOnRoute(points,p){
    const lens=points.slice(1).map((b,i)=>Math.hypot(b[0]-points[i][0],b[1]-points[i][1]));
    let distance=p*lens.reduce((a,b)=>a+b,0),i=0;
    while(i<lens.length-1&&distance>lens[i]){distance-=lens[i++];}
    const a=points[i],b=points[i+1],q=Math.min(1,distance/Math.max(1,lens[i]));
    return {x:a[0]+(b[0]-a[0])*q,y:a[1]+(b[1]-a[1])*q,scale:a[2]+(b[2]-a[2])*q,dir:b[0]>=a[0]?1:-1};
  }
  // Five photo compositions on the compact, dry paved left forecourt of the
  // illustrated garden pool, following the dry diagonal lane beside its rim.
  // The couple proceeds from the front forecourt toward the rear urn and
  // returns along the very same path; separate parallel lanes avoid collisions.
  const gardenStops=[
    {photographer:[120,437],subject:[158,434]},
    {photographer:[133,427],subject:[173,423]},
    {photographer:[149,415],subject:[190,413]},
    {photographer:[165,403],subject:[209,401]},
    {photographer:[180,394],subject:[219,397]}
  ];
  const gardenHold=6.8,gardenWalk=3.4,gardenReturn=8.0;
  const gardenLength=gardenStops.length*gardenHold+(gardenStops.length-1)*gardenWalk+gardenReturn;
  const ease=x=>{x=smooth(x);return x*x*(3-2*x);};
  const facing=(from,to,fallback=1)=>Math.abs(to[0]-from[0])<.01?fallback:Math.sign(to[0]-from[0]);
  function gardenStory(t){
    const time=((t%gardenLength)+gardenLength)%gardenLength,span=gardenHold+gardenWalk;
    const index=Math.min(gardenStops.length-1,Math.floor(time/span)),local=time-index*span;
    const from=gardenStops[index],to=gardenStops[(index+1)%gardenStops.length];
    const walking=local>=gardenHold,walkDuration=index===gardenStops.length-1?gardenReturn:gardenWalk,
      q=walking?ease((local-gardenHold)/walkDuration):0;
    const interpolation=(a,b)=>a.map((v,i)=>v+(b[i]-v)*q);
    const P=interpolation(from.photographer,to.photographer),S=interpolation(from.subject,to.subject);
    // Camera lowered at arrival, raised, deliberately held for the photograph,
    // then lowered before the subject gestures toward the next composition.
    const camera=walking?0:ease((local-.8)/.95)*(1-ease((local-3.6)/.9));
    const click=!walking&&local>=2.7&&local<2.88;
    const guide=walking?0:ease((local-4.9)/.45)*(1-ease((local-6.25)/.45));
    const photoDir=walking?facing(from.photographer,to.photographer,facing(P,S)):facing(P,S);
    const subjectDir=walking||guide>.15?facing(from.subject,to.subject,facing(S,P)):facing(S,P);
    // The pair is calibrated to the nearby ceramic urn and fountain. The
    // few units deeper in the forecourt reduce size gently, not abruptly.
    const scale=y=>2.30+1.15*smooth((y-394)/43);
    return {index,local,walking,P,S,camera,click,guide,photoDir,subjectDir,photoScale:scale(P[1]),subjectScale:scale(S[1])*.98};
  }
  function life(t,env){
    const people=routes.map(([scene,points,period,offset,color,kind],i)=>{
      if(sceneSky?.late&&![6,7,8,16].includes(i))return null;
      if(!sceneSky?.late&&sceneSky?.quiet&&![0,3,6,7,8,11,12,16,17].includes(i))return null;
      const p=((t*.60+offset)%period)/period;
      return {...positionOnRoute(points,p),scene,phase:t*.68+i*.51,color,kind,alpha:env};
    }).filter(Boolean);
    const g=gardenStory(t);
    if(!sceneSky?.quiet)people.push({x:g.P[0],y:g.P[1],scale:g.photoScale,phase:t*.68+1.2,dir:g.photoDir,color:'#425d86',kind:'photo',alpha:env,scene:'street',performance:{walking:g.walking,camera:g.camera,click:g.click}},
      {x:g.S[0],y:g.S[1],scale:g.subjectScale,phase:t*.68,dir:g.subjectDir,color:'#b85b39',kind:'pose',alpha:env,scene:'street',performance:{walking:g.walking,guide:g.guide}},
      {x:580+Math.sin(t*.23)*2,y:712,scale:2.55,phase:t,dir:1,color:'#556e77',kind:'photo',alpha:env,scene:'street'},
      {x:425+Math.sin(t*.18)*2,y:710,scale:2.46,phase:t+1.3,dir:-1,color:'#9b694c',kind:'photo',alpha:env,scene:'street'},
      {x:195,y:385,scale:1.85,phase:t+3.1,dir:-1,color:'#b7a16b',kind:'photo',alpha:env,scene:'street'});
    people.sort((a,b)=>a.y-b.y).forEach(p=>{ctx.save();clipScene(p.scene);walker(p.x,p.y,p.scale,p.phase,p.dir,p.color,p.alpha,p.kind,p.performance);ctx.restore();});
  }
  function stop(){
    if(raf)cancelAnimationFrame(raf);raf=0;last=0;canvas.style.opacity='0';
    ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,canvas.width,canvas.height);
  }
  function frame(now){
    if (!visible||paused||document.hidden||!ready){stop();return;}
    if(!last||now-last>=(compact?50:40)){
      elapsed+=last?Math.min(now-last,100):0;
      last=now;ctx.setTransform(sx,0,0,sy,0,0);ctx.clearRect(0,0,W,H);
      // A continuous clock: no reset, still phase or blackout between cycles.
      const env=smooth(elapsed/420),t=elapsed/1000;canvas.style.opacity='1';
      patches.forEach(p=>warp(p,t,env));water(t,env);if(!sceneSky?.dark)gardenBirds(t,env);if(!sceneSky?.late)cafeDoor(t*.60,env);moroccanFlag(t,env);posters(t,env);life(t,env);sky?.rain(ctx,sceneSky,t,compact);
    }
    raf=requestAnimationFrame(frame);
  }
  function play(){
    if(paused||!visible||!ready||document.hidden||raf)return;
    last=0;raf=requestAnimationFrame(frame);
  }
  function initial(){fit();if(visible&&ready)play();}
  async function refreshSky(){if(!sky||document.hidden||!visible)return;await sky.refresh();if(!document.hidden&&visible&&ready&&tone(requestedSource)){for(const p of patches)if(p.p[0]===503||p.p[0]===817)prepareCrown(p);}}
  new ResizeObserver(initial).observe(img);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;if(visible){initial();refreshSky();}else stop();},{threshold:.08}).observe(figure);
  artSource.addEventListener('load',initial);
  img.addEventListener('load',initial);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();else {initial();play();refreshSky();}});
  // A tab can remain open through dusk; update only when its quantized light changes.
  setInterval(()=>{if(!document.hidden&&visible&&ready&&tone(requestedSource)){for(const p of patches)if(p.p[0]===503||p.p[0]===817)prepareCrown(p);}},60000);
  setInterval(refreshSky,300000);
  reduce.addEventListener?.('change',()=>{paused=reduce.matches;if(paused)stop();else initial();});
  initial();
})();
