(() => {
 'use strict';
 const panel=document.querySelector('[data-px-copy]');if(!panel)return;
 const copy=JSON.parse(panel.dataset.pxCopy),lang=panel.dataset.pxLang;if(!['fr','en','ar','es'].includes(lang))return;
 const $=id=>document.getElementById(id);
 const form=$('px-form'),submit=$('px-submit'),status=$('px-status'),success=$('px-success'),contact=$('px-contact'),result=$('result'),select=$('px-style');
 const cs=Object.fromEntries(['name','email','date','guests','budget','notes','fax'].map(k=>[k,$('px-'+k)]));
 if(!form||!submit||!status||!success||Object.values(cs).some(x=>!x))return;
 const endpoint='/site-contact?lang='+encodeURIComponent(lang)+'&topic=business';
 const buttons=[...document.querySelectorAll('.choice')];let category=-1,busy=false,sent=false,reviewed=false;
 const animate=()=>matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth';
 const displayContact=show=>{reviewed=show;contact.hidden=!show;result.hidden=!show;cs.name.disabled=!show;cs.email.disabled=!show;submit.disabled=!show||busy||sent;};
 const fieldsValid=()=>[cs.date,cs.guests,select,cs.budget,cs.notes].every(el=>el.reportValidity());
 const indicate=message=>{status.hidden=false;status.textContent=message;status.focus({preventScroll:true});status.scrollIntoView({block:'nearest'});};
 const summary=()=>[copy.categories[category][0],select.value,cs.date.value||copy.unset,copy.guests+': '+cs.guests.value,cs.budget.value.trim()?copy.budget+': '+cs.budget.value.trim():'',cs.notes.value.trim()].filter(Boolean).join(' · ');
 buttons.forEach(btn=>btn.addEventListener('click',()=>{
   if(busy||sent)return;category=Number(btn.dataset.kind);if(!copy.categories[category])return;
   buttons.forEach(b=>{b.classList.toggle('active',b===btn);b.setAttribute('aria-pressed',String(b===btn));b.setAttribute('aria-expanded',String(b===btn));});
   $('choice-title').textContent=copy.categories[category][0];select.replaceChildren(...copy.categories[category][2].map(value=>{const option=document.createElement('option');option.value=value;option.textContent=value;return option;}));
   panel.classList.add('open');status.hidden=true;displayContact(false);$('choice-title').focus({preventScroll:true});panel.scrollIntoView({block:'nearest',behavior:animate()});
 }));
 $('close').addEventListener('click',()=>{if(busy)return;panel.classList.remove('open');const selected=buttons[category];buttons.forEach(b=>{b.classList.remove('active');b.setAttribute('aria-pressed','false');b.setAttribute('aria-expanded','false');});if(selected)selected.focus();});
 $('review').addEventListener('click',()=>{if(busy||sent||category<0||!fieldsValid())return;$('summary').textContent=summary();displayContact(true);result.querySelector('h3').focus({preventScroll:true});result.scrollIntoView({block:'nearest',behavior:animate()});});
 [cs.date,cs.guests,select,cs.budget,cs.notes].forEach(el=>el.addEventListener('input',()=>{if(reviewed&&category>=0)$('summary').textContent=summary();}));
 form.addEventListener('submit',async event=>{
  event.preventDefault();if(busy||sent||category<0||!reviewed||!fieldsValid()||!cs.name.reportValidity()||!cs.email.reportValidity())return;
  if(!cs.name.value.trim()){cs.name.setCustomValidity(copy.name);cs.name.reportValidity();cs.name.addEventListener('input',()=>cs.name.setCustomValidity(''),{once:true});return;}
  busy=true;submit.disabled=true;const original=submit.innerHTML;submit.textContent=copy.sending;form.setAttribute('aria-busy','true');status.hidden=true;
  try{
   const body=[copy.headingmail,'',copy.name+': '+cs.name.value.trim(),copy.email+': '+cs.email.value.trim(),copy.categories[category][0],copy.plan+': '+select.value,copy.date+': '+(cs.date.value||copy.unset),copy.guests+': '+cs.guests.value,cs.budget.value.trim()?copy.budget+': '+cs.budget.value.trim():'',cs.notes.value.trim()?copy.notes+': '+cs.notes.value.trim():''].filter(Boolean).join('\n');
   if(body.length>4000)throw Error('length');const headers={Accept:'text/html'};
   const initial=await fetch(endpoint,{credentials:'same-origin',cache:'no-store',headers,redirect:'error'});if(!initial.ok)throw Error('initial');
   const contactDoc=new DOMParser().parseFromString(await initial.text(),'text/html');const token=contactDoc.querySelector('#site-contact-form input[name="csrf"]')?.value;
   if(!token||!contactDoc.querySelector('#site-contact-form select[name="topic"] option[value="business"]'))throw Error('token');
   const data=new URLSearchParams({csrf:token,topic:'business',email:cs.email.value.trim(),body,fax:cs.fax.value});
   const response=await fetch(endpoint,{method:'POST',credentials:'same-origin',cache:'no-store',headers,body:data,redirect:'follow'});
   if(response.status===429){indicate(copy.duplicate);return;}if(!response.ok)throw Error('failed');
   const landed=new URL(response.url,location.origin);const confirmation=new DOMParser().parseFromString(await response.text(),'text/html');
   if(landed.origin!==location.origin||landed.pathname!=='/site-contact'||landed.searchParams.get('sent')!=='1'||!confirmation.querySelector('section.confirmation[role="status"]'))throw Error('unconfirmed');
   sent=true;form.hidden=true;success.hidden=false;success.focus({preventScroll:true});success.scrollIntoView({block:'nearest'});buttons.forEach(btn=>btn.disabled=true);
  }catch(error){indicate(copy.error);}finally{busy=false;form.removeAttribute('aria-busy');if(!sent){submit.disabled=false;submit.innerHTML=original;}}
 });
})();
