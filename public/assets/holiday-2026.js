'use strict';
(()=>{
 // Marrakech observes GMT following decree 2.26.530; January 2 local midnight restores the ordinary site.
 const START=Date.parse('2026-12-25T00:00:00Z'),END=Date.parse('2027-01-02T00:00:00Z');
 const active=()=>Date.now()>=START&&Date.now()<END;
 if(!active()||!document.body||document.documentElement.classList.contains('gueliz-holiday-2026'))return;
 const root=document.documentElement;
 root.classList.add('gueliz-holiday-2026');
 // Tiny hand-drawn evergreen sprig and red berries: the original logo stays unchanged.
 const brand=document.querySelector('header .wordmark');
 let sprig=null;
 if(brand){
  brand.classList.add('holiday-wordmark');sprig=document.createElement('span');sprig.className='gueliz-holiday-sprig';sprig.setAttribute('aria-hidden','true');
  sprig.innerHTML='<svg viewBox="0 0 34 27" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><g fill="none" stroke="#28624b" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 22C13 13 21 7 30 3M10 17l-1-8m3 6l8 0m-4-4l-1-7m4 5l8 0m-3-3l1-5M8 20l-5-7m8 4l8 1"/><path d="M7 23C16 20 24 18 31 16M14 21l3 5m2-7l4 4m2-6l4 3"/></g><circle cx="9" cy="21" r="2.6" fill="#d94236"/><circle cx="14" cy="22" r="2.4" fill="#b82729"/><circle cx="12" cy="17.5" r="2.1" fill="#e2513d"/></svg>';
  brand.appendChild(sprig);
 }
 // The owner removed snowfall: no canvas, animation or motion event handlers.
 const expiry=window.setTimeout(()=>{
  root.classList.remove('gueliz-holiday-2026');brand?.classList.remove('holiday-wordmark');sprig?.remove();
 },Math.max(1,END-Date.now()));
})();
