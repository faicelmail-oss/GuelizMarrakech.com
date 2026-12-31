(() => {
  'use strict';
  const box = document.querySelector('[data-px-copy]');
  if (!box) return;
  const copy = JSON.parse(box.dataset.pxCopy), lang = box.dataset.pxLang;
  const by = id => document.getElementById(id);
  const form = by('px-form'), submit=by('px-submit'), status=by('px-status'), success=by('px-success');
  const controls = {name:by('px-name'),email:by('px-email'),date:by('px-date'),guests:by('px-guests'),duration:by('px-duration'),language:by('px-language'),pickup:by('px-pickup'),notes:by('px-notes'),fax:by('px-fax')};
  if(!['fr','en','ar','es'].includes(lang)||!form||!submit||!status||!success||Object.values(controls).some(x=>!x))return;
  const endpoint = '/site-contact?lang='+encodeURIComponent(lang)+'&topic=business';
  const headers = {Accept:'text/html'};
  let busy=false, sent=false;
  const submitText=()=>{submit.textContent=copy.send+' ↗';};
  const indicate = text => {status.hidden=false;status.textContent=text;status.focus({preventScroll:true});};
  submit.disabled=false;
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    if(busy||sent||!form.reportValidity())return;
    busy=true; submit.disabled=true;submit.textContent=copy.sending;form.setAttribute('aria-busy','true');status.hidden=true;status.textContent='';
    try{
      const interest = [...form.querySelectorAll('input[name="interest"]:checked')].map(e=>e.value);
      const labels={fr:'À définir ensemble',en:'To be discussed',ar:'نحددها معاً',es:'Lo decidimos juntos'};
      const lines=[copy.headingmail,'',`${copy.name}: ${controls.name.value.trim()}`,`${copy.email}: ${controls.email.value.trim()}`,`${copy.selected}: ${interest.join(', ') || labels[lang]}`,`${copy.guests}: ${controls.guests.value}`,`${copy.duration}: ${controls.duration.value}`,`${copy.language}: ${controls.language.value}`,`${copy.pickup.replace(/[?؟]+\s*$/,'').replace(/^¿/,'')}: ${controls.pickup.value}`];
      if(controls.date.value)lines.push(`${copy.date}: ${controls.date.value}`);
      if(controls.notes.value.trim())lines.push('',`${copy.notes}:`,controls.notes.value.trim());
      const body=lines.join('\n');
      if(body.length>4000)throw Error('length');
      const initial=await fetch(endpoint,{credentials:'same-origin',cache:'no-store',headers,redirect:'error'});
      if(!initial.ok)throw Error('initial');
      const page=new DOMParser().parseFromString(await initial.text(),'text/html');
      const token=page.querySelector('#site-contact-form input[name="csrf"]')?.value;
      const contactForm=page.querySelector('#site-contact-form');
      if(!token||!contactForm||!contactForm.querySelector('select[name="topic"] option[value="business"]'))throw Error('token');
      const data=new URLSearchParams({csrf:token,topic:'business',email:controls.email.value.trim(),body,fax:controls.fax.value});
      const result=await fetch(endpoint,{method:'POST',credentials:'same-origin',cache:'no-store',headers,body:data,redirect:'follow'});
      if(result.status===429){indicate(copy.duplicate);return;}
      if(!result.ok)throw Error('result');
      const landed=new URL(result.url,location.origin);
      const confirmation=new DOMParser().parseFromString(await result.text(),'text/html');
      if(landed.origin!==location.origin||landed.pathname!=='/site-contact'||landed.searchParams.get('sent')!=='1'||!confirmation.querySelector('section.confirmation[role="status"]'))throw Error('not confirmed');
      sent=true;form.hidden=true;success.hidden=false;success.focus({preventScroll:true});success.scrollIntoView({block:'nearest',behavior:'smooth'});
    }catch(error){indicate(copy.error);}
    finally{busy=false;form.removeAttribute('aria-busy');if(!sent){submit.disabled=false;submitText();}}
  });
})();
