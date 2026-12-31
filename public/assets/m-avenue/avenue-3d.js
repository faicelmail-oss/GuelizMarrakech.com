/* A source-plan-guided spatial illustration. No third-party maps or tracking. */
window.MAvenueScene = class {
  constructor(canvas, entries, onFrame) {
    this.canvas=canvas; this.entries=entries; this.onFrame=onFrame; this.gl=canvas.getContext('webgl',{antialias:true,alpha:false,powerPreference:'high-performance'});
    if(!this.gl)throw new Error('WebGL unavailable');
    this.gl.enable(this.gl.DEPTH_TEST); this.gl.disable(this.gl.CULL_FACE);
    this.mode='walk';this.z=-32;this.yaw=-.10;this.pitch=0;this.zoom=1;this.target=null;this.data=[];this.stores=[];
    this.vertices=[];this.seed=132;this.makeScene();this.init();this.resize();
    this.ro=new ResizeObserver(()=>this.resize());this.ro.observe(canvas);
    this.running=true;this.last=0;this.raf=requestAnimationFrame(t=>this.tick(t));
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();this.running=false;});
  }
  random(){this.seed=(Math.imul(this.seed,1664525)+1013904223)|0;return (this.seed>>>0)/4294967296;}
  hex(s){return [parseInt(s.slice(1,3),16)/255,parseInt(s.slice(3,5),16)/255,parseInt(s.slice(5,7),16)/255];}
  tri(a,b,c,col,mat=0){let u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],l=Math.hypot(...n)||1;n=n.map(x=>x/l);let k=this.hex(col);for(let p of [a,b,c])this.vertices.push(...p,...n,...k,mat);}
  quad(a,b,c,d,col,mat=0){this.tri(a,b,c,col,mat);this.tri(a,c,d,col,mat);}
  box(x,y,z,w,h,d,c,mat=0){
    let a=[x-w/2,y,z-d/2],b=[x+w/2,y,z-d/2],q=[x+w/2,y,z+d/2],p=[x-w/2,y,z+d/2],A=[a[0],y+h,a[2]],B=[b[0],y+h,b[2]],Q=[q[0],y+h,q[2]],P=[p[0],y+h,p[2]];
    this.quad(a,b,q,p,c,mat);this.quad(A,P,Q,B,c,mat);this.quad(a,A,B,b,c,mat);this.quad(b,B,Q,q,c,mat);this.quad(q,Q,P,p,c,mat);this.quad(p,P,A,a,c,mat);
  }
  cyl(x,y,z,r0,r1,h,c,n=8){
    for(let i=0;i<n;i++){let a=i*6.283185/n,b=(i+1)*6.283185/n;
      let p=[x+r0*Math.cos(a),y,z+r0*Math.sin(a)],q=[x+r0*Math.cos(b),y,z+r0*Math.sin(b)],P=[x+r1*Math.cos(a),y+h,z+r1*Math.sin(a)],Q=[x+r1*Math.cos(b),y+h,z+r1*Math.sin(b)];
      this.quad(p,q,Q,P,c);this.tri(P,Q,[x,y+h,z],c);}
  }
  palm(x,z,h){
    this.cyl(x,.18,z,.18,.11,h,'#98734d',9);
    for(let k=1;k<h;k+=.32)this.cyl(x,k,z,.15,.13,.045,'#b1956b',7);
    this.cyl(x,h-.16,z,.25,.24,.55,'#5d7351',8);
    for(let i=0;i<18;i++){
      let a=i*6.283/18+this.random()*.2,L=1.6+this.random()*1.7,dx=Math.cos(a),dz=Math.sin(a),px=-dz,pz=dx;
      let p=[x,h+.35,z];
      for(let j=1;j<=6;j++){let t=j/6, r=L*t,y=h+.35+Math.sin(t*3.1)*1.05-t*t*1.35;
        let q=[x+dx*r,y,z+dz*r],mid=(j-.5)/6,ww=.035+.11*Math.sin(mid*Math.PI);
        let c=i%3===0?'#49674e':i%3===1?'#68835d':'#3e5a48';
        this.tri(p,[q[0]+px*ww,q[1]-.06,q[2]+pz*ww],q,c);this.tri(p,q,[q[0]-px*ww,q[1]-.06,q[2]-pz*ww],c);
        if(j>1)for(let sign of [-1,1])for(let n=0;n<3;n++){let f=n/3,r0=p.map((v,k)=>v+(q[k]-v)*f),r1=p.map((v,k)=>v+(q[k]-v)*(f+.13));let leaf=.45*Math.sin(mid*Math.PI)+.14;this.tri(r0,r1,[r0[0]+sign*px*leaf-dx*.25,r0[1]-.18,r0[2]+sign*pz*leaf-dz*.25],c);}
        p=q;}
    }
  }
  planter(x,z,w=2.1,d=2.2){
    this.box(x,.01,z,w,.3,d,'#b69579');this.box(x,.31,z,w-.19,.06,d-.19,'#637653');
    for(let i=0;i<8;i++){let xx=x+(this.random()-.5)*(w-.3),zz=z+(this.random()-.5)*(d-.3);this.cyl(xx,.35,zz,.33,.13,.2+this.random()*.28,i%2?'#627d57':'#819067',6);}
  }
  facade(store, z, depth, side, index){
    let s=side==='left'?-1:1,edge= Math.abs(z+286)<32?18:13;
    let x=s*(edge+5.7),h=10+(index%4)*1.6,fac=s*edge;
    let stone=['#c7a687','#c4a084','#b99275','#d2b69a','#bfa88f'][index%5],trim='#d9bda0';
    this.box(x,0,z,11.4,h,depth-.14,stone,2);
    this.box(x,h,z,11.75,.28,depth+.08,trim);this.box(x,h+.28,z,11.2,.43,depth-.17,'#a38b73');
    this.box(fac,3.55,z,.42,.25,depth-.12,'#b28a6e');
    // Recessed ground-floor glazing with bronze/charcoal mullions.
    let panels=Math.max(1,Math.floor(depth/2.5));
    for(let i=0;i<panels;i++){
      let zz=z-depth/2+(i+.5)*depth/panels,w=depth/panels-.20;
      this.box(fac-s*.035,.18,zz,.09,3.0,w,'#374c4c',3);
      this.box(fac-s*.11,.18,zz,.18,.14,w,'#77644e');
      this.box(fac-s*.12,.18,zz-w/2,.12,3,.12,'#655943');
      this.box(fac-s*.15,2.77,zz,.12,.07,w,'#a9967d');
    }
    this.box(fac-s*.13,3.34,z,.22,.52,Math.max(1,depth-.36),'#403a33');
    // Natural stone slab courses, windows and balcony ledges.
    for(let y=4.4;y<h-1;y+=2.9){
      this.box(fac-s*.06,y-.22,z,.23,.13,depth-.22,trim);
      let n=Math.max(1,Math.round(depth/3.3));
      for(let j=0;j<n;j++){
        let zz=z-depth/2+(j+.5)*depth/n,ww=Math.min(1.7,depth/n-.4);
        this.box(fac-s*.1,y,zz,.11,1.66,ww,'#566562',3);
        this.box(fac-s*.22,y-.10,zz,.45,.12,ww+.2,'#b99b80');
        this.box(fac-s*.25,y+.7,zz,.12,.05,ww,'#b8b2a1');
        this.box(fac-s*.22,y,zz+ww/2,.08,1.66,.08,'#a88a70');
        if(index%3===0){this.box(fac-s*.42,y-.17,zz,.8,.10,ww+.44,'#c5a58b');this.box(fac-s*.73,y-.05,zz,.06,.65,ww+.3,'#7c7568',3);for(let n=0;n<4;n++)this.box(fac-s*.83,y-.05,zz-ww/2+n*ww/3,.07,.7,.045,'#987f65');}
      }
    }
    if(store.category==='dining'){
      let shade=['#d9c6a9','#855c49','#686b51'][index%3];
      this.box(fac-s*1.25,2.77,z,2.45,.12,depth-.3,shade);
      let count=Math.min(3,Math.max(1,Math.floor(depth/5)));
      for(let k=0;k<count;k++){let zz=z-depth/2+(k+.5)*depth/count;
        this.cyl(fac-s*2.7,.1,zz,.45,.24,.63,'#75614d',12);this.cyl(fac-s*2.7,.73,zz,.72,.72,.07,'#b19b7c',12);
        for(let o of [-1,1]){this.box(fac-s*2.7,.1,zz+o*.92,.55,.49,.52,'#806d54');this.box(fac-s*2.7,.54,zz+o*1.16,.55,.45,.11,'#806d54');}
      }
    }
    this.stores.push({entry:store,x:fac-s*.5,y:3.64,z:Math.max(-498,Math.min(-3,z))});
  }
  makeScene(){
    this.box(0,-.17,-250,90,.16,525,'#cfbda5',1);
    this.box(0,0,-250,23,.06,510,'#d7c6ae',1);
    // M Square is a wider open court, with flanking landscape instead of a wall.
    this.box(0,0,-286,35,.065,64,'#d9c8b3',1);this.box(0,.065,-286,5.1,.20,22,'#bea790');this.box(0,.27,-286,4.7,.035,21.5,'#507e87',4);for(let j=0;j<5;j++)this.cyl(0,.3,-279-j*3.2,.035,.025,.32,'#d8e6e5',6);
    for(let z=0;z>-505;z-=13.8){
      if(z<-255&&z>-320)continue;
      for(let s of [-1,1]){
        let x=s*8.6;
        this.planter(x,z,2.5,2.8);
        this.palm(x,z,5.4+this.random()*2.5);
        if(Math.round(z/13.8)%2===0){this.box(s*6.6,.1,z+4,1.55,.47,.47,'#9b795a');this.box(s*6.6,.56,z+4,1.65,.08,.54,'#786147');}
        if(Math.round(z/13.8)%3===0){this.cyl(s*10.4,.05,z+6,.055,.055,4.2,'#655b4f');this.box(s*10.4,4.22,z+6,.45,.13,.45,'#e4d8b8');}
      }
    }
    for(let s of [-1,1]){
      for(let z of [-259,-315]){this.planter(s*13.4,z,3.5,3.5);this.palm(s*13.4,z,7.5);}
      this.box(s*13.8,.07,-287,2.9,.26,16,'#b49d83');
      this.box(s*13.8,.36,-287,2.4,.10,14.4,'#718f92',4);
    }
    let mapped=this.entries.filter(x=>x.side&&Number.isFinite(x.planY));
    for(let side of ['left','right']){
      let a=mapped.filter(x=>x.side===side).sort((a,b)=>a.planY-b.planY);
      let ps=a.map(x=>-4-(x.planY-54)/1536*492);
      for(let i=0;i<a.length;i++){
        let p=ps[i],last=i? (ps[i-1]+p)/2:0, next=i<ps.length-1?(ps[i+1]+p)/2:-502;
        let d=Math.max(1.6,Math.min(24,last-next));this.facade(a[i],p,d,side,i);
      }
    }
    // Low perimeter context with distinctive silhouettes rather than an invented survey.
    this.box(-34,0,-244,10,8,508,'#c4ab93');this.box(34,0,-244,10,7.5,508,'#bf9e86');
    this.box(0,-.02,6,26,.1,8,'#b2a08a',1);
    this.box(0,-.02,-506,26,.1,10,'#b2a08a',1);
  }
  shader(type,source){let gl=this.gl,s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
  init(){
    let gl=this.gl,vs=this.shader(gl.VERTEX_SHADER,`attribute vec3 p;attribute vec3 n;attribute vec3 c;attribute float m;uniform mat4 vp;varying vec3 w;varying vec3 norm;varying vec3 color;varying float mat;void main(){w=p;norm=n;color=c;mat=m;gl_Position=vp*vec4(p,1.);}`),
    fs=this.shader(gl.FRAGMENT_SHADER,`precision mediump float;varying vec3 w;varying vec3 norm;varying vec3 color;varying float mat;uniform vec3 eye;uniform float dusk;
    void main(){vec3 N=normalize(norm),sun=normalize(vec3(-.6,.95,.45));float light=.72+.32*max(0.,dot(N,sun));vec3 col=color*light;
    float noise=fract(sin(dot(floor(w*8.),vec3(12.9898,78.233,37.719)))*43758.5453);
    if(mat>.5&&mat<1.5){vec2 tile=vec2(w.x*1.35+mod(floor(w.z*1.5),2.)*.5,w.z*1.5);float line=min(fract(tile.x),fract(tile.y));col*=.97+.035*noise;if(line<.021)col*=.85;float shade=smoothstep(0.,3.5,abs(w.x+8.));col*=.84+.16*shade;float dz=mod(-w.z+6.,13.8)-6.;vec2 shadow=vec2(w.x-(-4.4),dz+(.55*w.x+3.));float foliage=1.-smoothstep(.7,3.8,length(vec2(shadow.x*.8,shadow.y)));col*=1.-.20*foliage*(1.-dusk);}
    if(mat>1.5&&mat<2.5){col*=.985+.02*noise;if(fract(w.y*1.75)<.013)col*=.94;}
    if(mat>2.5&&mat<3.5){float shine=.2+.2*max(0.,N.y)+.09*sin(w.y*.65+w.z*.05);col+=vec3(.27,.34,.34)*shine;col=mix(col,vec3(.79,.57,.29),dusk*.56);}
    if(mat>3.5)col+=vec3(.03,.07,.08)*sin(w.z*6.+w.x*2.)+vec3(.06,.07,.07);
    float fog=smoothstep(85.,560.,distance(eye,w));vec3 sky=mix(vec3(.74,.82,.84),vec3(.23,.27,.39),dusk);col=mix(col,sky,fog*.72);
    col=mix(col,col*vec3(.73,.68,.77)+vec3(.015,.008,.0),dusk);gl_FragColor=vec4(col,1.);}`);
    let pr=gl.createProgram();gl.attachShader(pr,vs);gl.attachShader(pr,fs);gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pr));gl.useProgram(pr);let buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(this.vertices),gl.STATIC_DRAW);this.count=this.vertices.length/10;
    for(let [name,size,offset] of [['p',3,0],['n',3,3],['c',3,6],['m',1,9]]){let a=gl.getAttribLocation(pr,name);gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,size,gl.FLOAT,false,40,offset*4);}
    this.pr=pr;this.vp=gl.getUniformLocation(pr,'vp');this.eyeUniform=gl.getUniformLocation(pr,'eye');this.duskUniform=gl.getUniformLocation(pr,'dusk');this.vertices=[];
  }
  static perspective(f,a,n,fz){let k=1/Math.tan(f/2),r=1/(n-fz);return [k/a,0,0,0,0,k,0,0,0,0,(fz+n)*r,-1,0,0,2*fz*n*r,0];}
  static look(eye,target){
    let z=eye.map((x,i)=>x-target[i]);let norm=a=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l);};z=norm(z);let x=norm([z[2],0,-z[0]]),y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]],dot=(a,b)=>a.reduce((r,x,i)=>r+x*b[i],0);return [x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1];
  }
  static multiply(a,b){let r=[];for(let i=0;i<4;i++)for(let j=0;j<4;j++)r.push(a[j]*b[i*4]+a[j+4]*b[i*4+1]+a[j+8]*b[i*4+2]+a[j+12]*b[i*4+3]);return r;}
  resize(){let r=this.canvas.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,1.65);this.canvas.width=Math.max(1,Math.round(r.width*d));this.canvas.height=Math.max(1,Math.round(r.height*d));this.gl.viewport(0,0,this.canvas.width,this.canvas.height);this.dirty=true;}
  walk(delta){this.target=null;this.z=Math.max(-494,Math.min(-5,this.z+delta));this.dirty=true;}
  rotate(dx,dy){this.target=null;this.yaw+=dx;this.pitch=Math.max(-.55,Math.min(.5,this.pitch+dy));this.dirty=true;}
  setMode(mode){this.mode=mode;this.yaw=0;this.pitch=0;this.target=null;this.dirty=true;}
  focus(id){let s=this.stores.find(s=>s.entry.officialId===id);if(!s)return false;this.mode='walk';this.target={z:s.z+Math.min(4,Math.abs(s.z+5)),yaw:s.x<0?-1.26:1.26};this.dirty=true;return true;}
  project(x,y,z){let a=this.matrix,v=[x,y,z,1],p=[0,0,0,0];for(let i=0;i<4;i++)for(let j=0;j<4;j++)p[i]+=a[j*4+i]*v[j];if(p[3]<=0)return null;return {x:(p[0]/p[3]*.5+.5)*100,y:(.5-p[1]/p[3]*.5)*100,depth:p[3]};}
  tick(t){
    if(!this.running)return;
    if(this.target){let dz=this.target.z-this.z,dy=this.target.yaw-this.yaw;this.z+=dz*.11;this.yaw+=dy*.11;if(Math.abs(dz)<.12&&Math.abs(dy)<.004)this.target=null;this.dirty=true;}
    if(this.dirty){
      let gl=this.gl,eye,at;
      if(this.mode==='aerial'){let z=this.z-100;let a=this.yaw+.55,dist=150/this.zoom;eye=[Math.sin(a)*dist,75/this.zoom,z+Math.cos(a)*dist];at=[0,0,z-40];}
      else {eye=[0,1.85,this.z];at=[Math.sin(this.yaw)*Math.cos(this.pitch)*14,1.85+Math.sin(this.pitch)*14,this.z-Math.cos(this.yaw)*Math.cos(this.pitch)*14];}
      this.matrix=MAvenueScene.multiply(MAvenueScene.perspective(this.mode==='aerial'?.96:1.08,this.canvas.width/this.canvas.height,.15,900),MAvenueScene.look(eye,at));
      let dusk=this.dusk?1:0;gl.clearColor(.73-.48*dusk,.82-.54*dusk,.85-.42*dusk,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.uniformMatrix4fv(this.vp,false,new Float32Array(this.matrix));gl.uniform3fv(this.eyeUniform,new Float32Array(eye));gl.uniform1f(this.duskUniform,dusk);gl.drawArrays(gl.TRIANGLES,0,this.count);this.dirty=false;this.onFrame(this);
    }
    this.raf=requestAnimationFrame(t=>this.tick(t));
  }
};
