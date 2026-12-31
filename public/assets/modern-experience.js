(() => {
  'use strict';
  const panel=document.querySelector('[data-px-copy]');
  if(!panel)return;
  const copy=JSON.parse(panel.dataset.pxCopy),lang=panel.dataset.pxLang;
  const $=id=>document.getElementById(id);
  const form=$('px-form'),submit=$('px-submit'),status=$('px-status'),success=$('px-success');
  if(!form||!submit||!status||!success||!['fr','en','ar','es'].includes(lang))return;
  const pages=Array.from(form.querySelectorAll('[data-step]')),progress=Array.from(form.querySelectorAll('[data-step-label]'));
  const cs=Object.fromEntries(['name','email','date','guests','duration','language','pickup','notes','fax'].map(k=>[k,$('px-'+k)]));
  if(pages.length!==3||Object.values(cs).some(x=>!x))return;
  const endpoint='/site-contact?lang='+encodeURIComponent(lang)+'&topic=business';
  let step=0,busy=false,sent=false;
  const showStep=(n,focus=true)=>{
    step=Math.max(0,Math.min(pages.length-1,n));
    pages.forEach((p,k)=>{p.hidden=k!==step;});
    progress.forEach((p,k)=>{p.classList.toggle('mx-past',k<step);if(k===step)p.setAttribute('aria-current','step');else p.removeAttribute('aria-current');});
    status.hidden=true;
    if(focus){
      const h=pages[step].querySelector('h3');
      h.focus({preventScroll:true});
      const rect=panel.getBoundingClientRect();
      if(rect.top<0||rect.top>innerHeight*.65)panel.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
    }
  };
  const validPage=n=>{
    const inputs=Array.from(pages[n].querySelectorAll('input,select,textarea')).filter(x=>x!==cs.fax);
    for(const input of inputs){if(!input.checkValidity()){if(n!==step)showStep(n,false);input.reportValidity();return false;}}
    return true;
  };
  const indicate=message=>{status.hidden=false;status.textContent=message;status.focus({preventScroll:true});status.scrollIntoView({block:'nearest'});};
  form.querySelectorAll('[data-next]').forEach(btn=>btn.addEventListener('click',()=>{if(!busy&&validPage(step))showStep(step+1);}));
  form.querySelectorAll('[data-back]').forEach(btn=>btn.addEventListener('click',()=>{if(!busy)showStep(step-1);}));
  showStep(0,false);
  submit.disabled=false;
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    if(busy||sent)return;
    if(step!==2){if(validPage(step))showStep(step+1);return;}
    for(let n=0;n<3;n++)if(!validPage(n))return;
    if(!cs.name.value.trim()){cs.name.setCustomValidity(copy.name);cs.name.reportValidity();cs.name.addEventListener('input',()=>cs.name.setCustomValidity(''),{once:true});return;}
    busy=true;submit.disabled=true;submit.textContent=copy.sending;form.setAttribute('aria-busy','true');status.hidden=true;
    try{
      const selected=[...form.querySelectorAll('input[name="interest"]:checked')].map(e=>e.value);
      const unset={fr:'À définir ensemble',en:'To be discussed',ar:'نحددها معاً',es:'Lo decidimos juntos'}[lang];
      const lines=[copy.headingmail,'',copy.name+': '+cs.name.value.trim(),copy.email+': '+cs.email.value.trim(),copy.selected+': '+(selected.join(', ')||unset),copy.guests+': '+cs.guests.value,copy.duration+': '+cs.duration.value,copy.language+': '+cs.language.value,copy.pickup.replace(/[?؟]+\s*$/,'').replace(/^¿/,'')+': '+cs.pickup.value];
      if(cs.date.value)lines.push(copy.date+': '+cs.date.value);
      if(cs.notes.value.trim())lines.push('',copy.notes+':',cs.notes.value.trim());
      const body=lines.join('\n');
      if(body.length>4000)throw Error('length');
      const headers={Accept:'text/html'};
      const initial=await fetch(endpoint,{credentials:'same-origin',cache:'no-store',headers,redirect:'error'});
      if(!initial.ok)throw Error('initial');
      const contact=new DOMParser().parseFromString(await initial.text(),'text/html');
      const token=contact.querySelector('#site-contact-form input[name="csrf"]')?.value;
      if(!token||!contact.querySelector('#site-contact-form select[name="topic"] option[value="business"]'))throw Error('token');
      const data=new URLSearchParams({csrf:token,topic:'business',email:cs.email.value.trim(),body,fax:cs.fax.value});
      const result=await fetch(endpoint,{method:'POST',credentials:'same-origin',cache:'no-store',headers,body:data,redirect:'follow'});
      if(result.status===429){indicate(copy.duplicate);return;}
      if(!result.ok)throw Error('failed');
      const landed=new URL(result.url,location.origin);
      const confirmation=new DOMParser().parseFromString(await result.text(),'text/html');
      if(landed.origin!==location.origin||landed.pathname!=='/site-contact'||landed.searchParams.get('sent')!=='1'||!confirmation.querySelector('section.confirmation[role="status"]'))throw Error('unconfirmed');
      sent=true;form.hidden=true;success.hidden=false;success.focus({preventScroll:true});success.scrollIntoView({block:'nearest'});
    }catch(error){indicate(copy.error);}
    finally{busy=false;form.removeAttribute('aria-busy');if(!sent){submit.disabled=false;submit.textContent=copy.send+' →';}}
  });
})();
