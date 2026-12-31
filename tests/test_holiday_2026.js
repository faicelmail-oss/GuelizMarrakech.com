'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const code=fs.readFileSync(path.join(__dirname,'../public/assets/holiday-2026.js'),'utf8');
function test(date,motion=false,hidden=false,mobile=false){
 let frames=0,cancels=0,timer=null,listener={},choices={},draws=0;
 const ctx={setTransform(){},clearRect(){draws++},arc(){},beginPath(){},fill(){},stroke(){},save(){},restore(){},translate(){},rotate(){},moveTo(){},lineTo(){}};
 function el(tag){let e={tag,className:'',children:[],attrs:{},clientWidth:mobile?390:1440,clientHeight:420};let classes=new Set();e.classList={add(v){classes.add(v)},contains(v){return classes.has(v)},remove(v){classes.delete(v)}};e.setAttribute=(k,v)=>e.attrs[k]=v;e.appendChild=(x)=>{e.children.push(x);x.parent=e};e.remove=()=>{if(e.parent)e.parent.children=e.parent.children.filter(x=>x!==e)};e.getContext=()=>ctx;return e}
 const body=el('body'),brand=el('a'),root=el('html');
 const document={body,documentElement:root,hidden,querySelector:s=>s==='header .wordmark'?brand:null,createElement:el,addEventListener:(k,fn)=>listener[k]=fn,removeEventListener:k=>delete listener[k]};
 const window={matchMedia:q=>choices[q]||(choices[q]={matches:q.includes('reduced')?motion:mobile,addEventListener(k,f){this.handler=f},removeEventListener(){}}),requestAnimationFrame:f=>{frames++;window.next=f;return frames},cancelAnimationFrame(){cancels++},setTimeout(f,n){timer=f;return 1},clearTimeout(){},addEventListener(){},removeEventListener(){},devicePixelRatio:3};
 class FixedDate extends Date{static now(){return Date.parse(date)}}
 vm.runInNewContext(code,{document,window,Date:FixedDate,Math});
 return {body,brand,root,document,window,choices,listener,get frames(){return frames},get cancels(){return cancels},get draws(){return draws},expire:()=>timer?.()};
}
for(const motion of [false,true])for(const mobile of [false,true])for(const hidden of [false,true]){
 let r=test('2026-12-25T18:00:00Z',motion,hidden,mobile);
 assert(r.root.classList.contains('gueliz-holiday-2026'));assert.equal(r.brand.children.length,1);
 assert.equal(r.body.children.length,0);assert.equal(r.frames,0);assert.equal(r.draws,0);
 r.expire();assert.equal(r.brand.children.length,0);assert(!r.root.classList.contains('gueliz-holiday-2026'));
}
for(const day of ['2026-12-24T18:00:00Z','2027-01-02T00:00:00Z','2027-01-03T00:00:00Z']){let x=test(day);assert.equal(x.brand.children.length,0);assert.equal(x.body.children.length,0);assert.equal(x.frames,0)}
assert(test('2027-01-01T23:59:59Z').root.classList.contains('gueliz-holiday-2026'));
assert(!test('2026-12-24T23:59:59Z').root.classList.contains('gueliz-holiday-2026'));
console.log('No snowfall, canvas or animation on any device; static sprig expires correctly.');
