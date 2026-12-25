/* Native details work without JS. Enhance them into a single, animated directory.
   Leave all real destination URLs in the document; keyboard and touch both work. */
(() => {
 const root=document.querySelector('.quarter-chapters');
 if(!root)return;
 const chapters=[...root.querySelectorAll('.quarter-chapter')];
 const reduce=matchMedia('(prefers-reduced-motion: reduce)');
 const mobile=matchMedia('(max-width:850px)');
 let pending=false;
 chapters.forEach(chapter=>{
  chapter.addEventListener('toggle',()=>{
   if(!chapter.open||pending)return;
   pending=true;
   chapters.forEach(other=>{if(other!==chapter)other.open=false});
   if(!reduce.matches){
    const body=chapter.querySelector('.quarter-chapter-body');
    if(mobile.matches)body.animate([{clipPath:'inset(0 0 100% 0)',opacity:.3},{clipPath:'inset(0)',opacity:1}],{duration:280,easing:'cubic-bezier(.22,.8,.2,1)'});
    body.querySelectorAll('.quarter-destination').forEach((a,i)=>a.animate([{opacity:0,translate:'0 6px'},{opacity:1,translate:'0 0'}],{duration:260,delay:35*i,fill:'backwards',easing:'cubic-bezier(.22,.8,.2,1)'}));
   }
   pending=false;
  });
 });
})();
