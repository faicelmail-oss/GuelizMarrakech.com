'use strict';
(()=>{
// Network optimization prior to the server's authoritative 500 kB WebP cap.
// Never send original metadata for browser-decoded uploads.
const MAX=1_250_000;
async function prepare(file){
 if(!file||file.size>25*1024*1024)throw Error('photo');
 const ok=/^image\/(?:jpeg|png|webp)$/i.test(file.type||'');
 if(ok&&file.size<=MAX)return file;
 let image,url;
 try{if(typeof createImageBitmap==='function')image=await createImageBitmap(file)}catch{}
 if(!image){url=URL.createObjectURL(file);try{image=await new Promise((resolve,reject)=>{let i=new Image();i.onload=()=>resolve(i);i.onerror=reject;i.src=url})}catch(e){URL.revokeObjectURL(url);throw e}}
 try{let w=image.naturalWidth||image.width,h=image.naturalHeight||image.height,scale=Math.min(1,1800/Math.max(w,h)),canvas=document.createElement('canvas');
 for(let i=0;i<5;i++){canvas.width=Math.max(1,Math.round(w*scale));canvas.height=Math.max(1,Math.round(h*scale));let ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(image,0,0,canvas.width,canvas.height);for(let q of [.94,.9,.85]){const b=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',q));if(b&&b.size<=MAX)return new File([b],'photo.jpg',{type:'image/jpeg'})}scale*=.85}throw Error('photo');
 }finally{if(url)URL.revokeObjectURL(url);if(image?.close)image.close()}
}
window.GuelizPhotoUpload={prepare};
for(const f of document.querySelectorAll('form[data-photo-upload]')){
 f.addEventListener('submit',async e=>{e.preventDefault();const choose=f.querySelector('input[type=file]'),btn=f.querySelector('button[type=submit],button'),msg=f.querySelector('.photo-upload-message'),files=[...choose.files];if(!files.length||files.length>4){msg.textContent=f.dataset.error;return}btn.disabled=true;msg.textContent='…';try{const fd=new FormData(f);fd.delete(choose.name);for(const file of files)fd.append(choose.name,await prepare(file),'photo.'+(file.type==='image/png'&&file.size<=MAX?'png':'jpg'));const headers={};if(f.dataset.token)headers['X-CSRF-Token']=f.dataset.token;const r=await fetch(f.action,{method:'POST',credentials:'same-origin',headers,body:fd});if(!r.ok)throw Error('photo');msg.textContent=f.dataset.success;f.reset();location.reload()}catch{msg.textContent=f.dataset.error;btn.disabled=false}});
}
})();
