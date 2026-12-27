/* Marrakech sky: astronomical positions, nearby observed weather, and seasonal illustration.
   SunCalc 1.9.0 is bundled locally with its BSD license. Weather: NOAA/NWS AWC GMMX. */
(() => {
  'use strict';
  const LAT=31.635,LON=-8.009,DEG=180/Math.PI;
  // Morocco restored permanent legal GMT on 20 September 2026 (decree 2.26.530).
  // Use UTC explicitly so older phone timezone databases do not introduce an hour offset.
  const TZ='UTC';
  const formatter=new Intl.DateTimeFormat('en-GB',{timeZone:TZ,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  const clamp=(n,a=0,b=1)=>Math.max(a,Math.min(b,n));
  let observation=null, lastAttempt=0, inflight=null;
  function local(date){const p={};for(const v of formatter.formatToParts(date))if(v.type!=='literal')p[v.type]=+v.value;return p;}
  function activeWeather(date){const now=date.getTime()/1000;return observation&&observation.observedAt<=now&&now<=observation.validUntil?observation:null;}
  function accept(value,date=new Date()){
    const n=date.getTime()/1000;
    if(value?.station!=='GMMX'||value.status!=='observed'||value.kind!=='airport_observation'||!Number.isFinite(value.observedAt)||!Number.isFinite(value.validUntil)||value.observedAt>n+60||n-value.observedAt>7200||value.validUntil<=n||value.validUntil-value.observedAt>7200||!Number.isFinite(value.cloud)||!Number.isFinite(value.rain))return false;
    observation={...value,cloud:clamp(value.cloud),rain:clamp(value.rain)};return true;
  }
  async function refresh(){
    if(inflight)return inflight;
    if(Date.now()-lastAttempt<300000&&lastAttempt)return false;
    lastAttempt=Date.now();
    inflight=(async()=>{try{const r=await fetch('/api/weather/marrakech',{credentials:'omit',cache:'no-store',signal:typeof AbortSignal?.timeout==='function'?AbortSignal.timeout(14000):undefined});return r.ok&&accept(await r.json());}catch{return false;}finally{inflight=null;}})();return inflight;
  }
  function model(date=new Date()){
    const p=local(date),w=activeWeather(date),calc=window.SunCalc;
    let sun=null,moon=null,phase=null;
    if(calc){sun=calc.getPosition(date,LAT,LON);moon=calc.getMoonPosition(date,LAT,LON);phase=calc.getMoonIllumination(date);}
    const altitude=sun?sun.altitude*DEG:null;
    const late=p.hour>=0&&p.hour<6;
    const quiet=late||p.hour>=23||p.hour===6;
    // Current season confirmed by an eyewitness. Time-limited, not an annual assumption.
    const seasonal=(p.year===2026&&p.month===12&&p.day>=26)||(p.year===2027&&p.month===1&&p.day<=3);
    return {p,w,sun,moon,phase,altitude,late,quiet,seasonal,dark:altitude!==null&&altitude<-1,stars:altitude!==null&&altitude<-10&&!!w&&!w.obscured&&w.rain===0&&w.cloud<.55};
  }
  const rand=i=>{const x=Math.sin(i*37.431+931.817)*43758.5453;return x-Math.floor(x);};
  function paintSky(ctx,m,W=1000,H=750){
    const weather=m.w,cloud=weather?.cloud??0,rain=weather?.rain??0,obscured=!!weather?.obscured;
    const dark=m.dark,clear=weather&&!obscured&&cloud<.75&&rain===0;
    // A montage cannot represent a literal compass-oriented panorama. Place bodies
    // within the broad sky above the garden, respecting local altitude and phase.
    const pos=(body)=>{const a=body.azimuth*DEG,alt=body.altitude*DEG;return [152+280*clamp((a+180)/360),77-45*clamp(alt/80)];};
    if(m.stars){
      ctx.save();const count=m.phase?.fraction>.8?26:42;ctx.fillStyle='#f6e8c2';
      for(let i=0;i<count;i++){const x=27+rand(i+11)*948,y=14+rand(i+191)*147;ctx.globalAlpha=(.28+rand(i+520)*.37)*(1-cloud);ctx.beginPath();ctx.arc(x,y,.6+rand(i+341)*.7,0,Math.PI*2);ctx.fill();}
      ctx.restore();
    }
    if(clear&&m.sun&&m.sun.altitude*DEG>1){
      const [x,y]=pos(m.sun),r=15;ctx.save();ctx.globalAlpha=(1-cloud*.55)*.92;
      const halo=ctx.createRadialGradient(x,y,r*.2,x,y,r*2.7);halo.addColorStop(0,'rgba(255,230,151,.55)');halo.addColorStop(1,'rgba(255,230,151,0)');ctx.fillStyle=halo;ctx.fillRect(x-42,y-42,84,84);
      ctx.fillStyle='#f9de8d';ctx.strokeStyle='#c9a65f';ctx.lineWidth=.85;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.restore();
    }
    if(clear&&m.moon&&m.phase&&m.moon.altitude*DEG>1&&m.phase.fraction>.015&&(m.dark||m.phase.fraction>.35)){
      const [x,y]=pos(m.moon),r=14.5,f=clamp(m.phase.fraction);ctx.save();ctx.globalAlpha=(m.dark?.91:.58)*(1-cloud*.6);
      ctx.translate(x,y);ctx.rotate(m.phase.angle-m.moon.parallacticAngle-Math.PI/2);
      if(m.dark){const h=ctx.createRadialGradient(0,0,r*.3,0,0,r*2.3);h.addColorStop(0,'rgba(245,233,193,.26)');h.addColorStop(1,'rgba(245,233,193,0)');ctx.fillStyle=h;ctx.fillRect(-36,-36,72,72);}
      ctx.fillStyle=m.dark?'#354866':'#b9d1df';ctx.beginPath();ctx.arc(0,0,r,0,Math.PI*2);ctx.fill();
      // Project the terminator onto the disk. Its signed width is 1-2f;
      // this draws crescents, quarters, gibbous and full moons without text glyphs.
      ctx.fillStyle=m.dark?'#f4e7c1':'#fff4d5';ctx.beginPath();
      for(let i=0;i<=40;i++){const yy=-r+2*r*i/40, xx=Math.sqrt(Math.max(0,r*r-yy*yy));if(!i)ctx.moveTo(xx,yy);else ctx.lineTo(xx,yy);}
      for(let i=40;i>=0;i--){const yy=-r+2*r*i/40,xx=(1-2*f)*Math.sqrt(Math.max(0,r*r-yy*yy));ctx.lineTo(xx,yy);}ctx.closePath();ctx.fill();ctx.restore();
    }
    if(weather&&(cloud>.08||rain||obscured)){
      // Broad, softly shaded ink-wash clouds. A sky-only alpha mask is applied
      // by the illustration renderer, so no cloud appears on buildings or trees.
      const amount=Math.max(cloud,rain*.8,obscured?.7:0),count=Math.round(3+amount*9);
      ctx.save();ctx.globalAlpha=clamp(.24+amount*.53);
      for(let i=0;i<count;i++){
        const x=(i+.41)*W/count+((rand(i+93)-.5)*55),y=18+rand(i+33)*73,rx=50+rand(i+38)*(65+amount*110),ry=10+rand(i+82)*16+amount*10;
        ctx.save();ctx.translate(x,y);ctx.scale(1,ry/rx);
        const g=ctx.createRadialGradient(0,0,rx*.13,0,0,rx);g.addColorStop(0,dark?'rgba(130,151,177,.95)':rain?'rgba(124,147,157,.95)':'rgba(250,248,237,.96)');g.addColorStop(.58,dark?'rgba(111,132,161,.83)':rain?'rgba(149,164,170,.82)':'rgba(239,240,235,.78)');g.addColorStop(1,'rgba(190,201,211,0)');ctx.fillStyle=g;ctx.fillRect(-rx,-rx,2*rx,2*rx);ctx.restore();
      }
      if(amount>.62){ctx.globalAlpha=.24*amount;ctx.fillStyle=dark?'#53657d':'#b0bfc4';ctx.fillRect(0,0,W,H);}
      ctx.restore();
    }
  }
  function lights(ctx,m){
    if(!m.seasonal)return;
    const lit=m.altitude!==null&&m.altitude<-.8,glow=lit?1:0;
    // Overhead motifs across the foreground street of the architectural montage.
    // Slim supports at its edges, no changes to the original architecture.
    ctx.save();ctx.lineCap='round';ctx.lineJoin='round';
    const spans=[[25,575,485,586,31],[485,586,975,575,31]];
    for(const [x0,y0,x1,y1,sag] of spans){const y=(q)=>y0+(y1-y0)*q+4*sag*q*(1-q);
      ctx.strokeStyle=lit?'#735a44':'#695b44';ctx.lineWidth=lit?1:1.2;ctx.beginPath();for(let i=0;i<=40;i++){const q=i/40,x=x0+(x1-x0)*q;if(i)ctx.lineTo(x,y(q));else ctx.moveTo(x,y(q));}ctx.stroke();
      for(let i=0;i<=22;i++){let q=i/22,x=x0+(x1-x0)*q,yy=y(q);ctx.fillStyle=lit?'#ffe5a0':'#a3824b';if(glow){ctx.shadowColor='#fbc451';ctx.shadowBlur=6;}ctx.beginPath();ctx.arc(x,yy+1.9,lit?1.9:1.55,0,7);ctx.fill();ctx.shadowBlur=0;}
      for(const q of [.17,.39,.61,.83]){const x=x0+(x1-x0)*q,yy=y(q);ctx.strokeStyle=lit?'#ffe3a2':'#93734a';ctx.lineWidth=lit?2.05:1.65;ctx.beginPath();ctx.moveTo(x,yy);ctx.lineTo(x,yy+8);ctx.stroke();
        if(lit){ctx.shadowColor='#ffd15d';ctx.shadowBlur=12;}ctx.beginPath();const R=12,r=5.8,cy=yy+19;for(let j=0;j<10;j++){const a=-Math.PI/2+j*Math.PI/5,rr=j%2?r:R,xx=x+Math.cos(a)*rr,y2=cy+Math.sin(a)*rr;j?ctx.lineTo(xx,y2):ctx.moveTo(xx,y2);}ctx.closePath();ctx.stroke();ctx.shadowBlur=0;
      }
    }
    // Dark iron poles live at the street edges; the center post is behind the wires.
    for(const [x,y] of [[25,575],[485,586],[975,575]]){ctx.strokeStyle=lit?'#665d53':'#786d59';ctx.lineWidth=1.6;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x,718);ctx.stroke();ctx.fillStyle=lit?'#a89771':'#6e6556';ctx.fillRect(x-2,715,4,8);}
    ctx.restore();
  }
  function rain(ctx,m,t,compact){const w=m.w;if(!w||w.rain<=0)return;
    // Rain is visibly directional, not a speckled snowfall overlay. Keep it very
    // light on phones, and only draw the scene itself (never the page background).
    ctx.save();const count=Math.round((compact?48:85)*w.rain)+16;ctx.strokeStyle=m.dark?'#b8d2e5':'#557e96';ctx.lineWidth=compact?1.25:1.1;ctx.globalAlpha=.35+.16*w.rain;
    const slope=3+Math.min(11,(w.windKnots||0)*.35);ctx.beginPath();for(let i=0;i<count;i++){const start=rand(i+63)*1020-10, y=((rand(i+523)*760+t*(170+rand(i+8)*95))%760)-10,x=start+slope*(y/24);if(x>985||x<15||y<7||y>725)continue;const l=13+rand(i+180)*13;ctx.moveTo(x,y);ctx.lineTo(x+slope,y+l);}ctx.stroke();ctx.restore();
  }
  const text={fr:['Observation à Marrakech-Ménara','Météo momentanément indisponible'],en:['Marrakech-Menara observation','Weather temporarily unavailable'],ar:['رصد مطار مراكش المنارة','بيانات الطقس غير متاحة مؤقتاً'],es:['Observación en Marrakech-Menara','Datos del tiempo no disponibles temporalmente']};
  function caption(node,m){if(!node)return;const labels=text[document.documentElement.lang]||text.en;const w=m.w;node.hidden=false;
    const link=node.querySelector('a'),descr=node.querySelector('span');if(!link||!descr)return;
    if(w){const time=new Intl.DateTimeFormat(document.documentElement.lang||'en',{timeZone:TZ,hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(w.observedAt*1000));descr.textContent=labels[0]+' · '+(w.temperatureC===null?'':Math.round(w.temperatureC)+'°C · ')+time+' · ';link.textContent='METAR GMMX';link.hidden=false;}
    else{descr.textContent=labels[1];link.hidden=true;}
  }
  window.GuelizSky={model,refresh,paintSky,lights,rain,caption};
})();
