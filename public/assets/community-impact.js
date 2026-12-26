/* Meaningful votes on moderated contributions, not public identities or rankings. */
(() => {
 'use strict';
 const lang=['fr','en','ar','es'].includes(document.documentElement.lang)?document.documentElement.lang:'fr';
 const words={
 fr:['Utile','Vous avez trouvé ce contenu utile','Impossible d’enregistrer votre vote.','Vos contributions publiées','Avis','Photos','Questions','Merci de partager votre expérience et d’aider les autres à mieux connaître Guéliz.','Afficher le nombre de mes avis publiés sur mes avis publics','Votre identité ne figure pas sur les questions publiques. Vos lieux enregistrés et vos coordonnées restent privés.','avis publié','avis publiés','Contributeur Guéliz'],
 en:['Helpful','You found this helpful','Your vote could not be saved.','Your published contributions','Reviews','Photos','Questions','Thank you for sharing your experience and helping others get to know Guéliz.','Show the number of my published reviews alongside my public reviews','Your identity is not shown on public questions. Saved places and contact information remain private.','published review','published reviews','Guéliz contributor'],
 ar:['مفيد','وجدت هذا المحتوى مفيداً','تعذر حفظ تصويتك.','مساهماتك المنشورة','التقييمات','الصور','الأسئلة','شكراً لمشاركة تجربتك ومساعدة الآخرين على التعرف على جليز.','عرض عدد تقييماتي المنشورة إلى جانب تقييماتي العامة','لا تُعرض هويتك في الأسئلة العامة. تبقى أماكنك المحفوظة وبيانات الاتصال خاصة.','تقييم منشور','تقييمات منشورة','مساهم في جليز'],
 es:['Útil','Te ha resultado útil','No se pudo guardar tu voto.','Tus contribuciones publicadas','Reseñas','Fotos','Preguntas','Gracias por compartir tu experiencia y ayudar a otros a conocer Guéliz.','Mostrar el número de mis reseñas publicadas junto a mis reseñas públicas','Tu identidad no aparece en las preguntas públicas. Tus lugares guardados y datos de contacto permanecen privados.','reseña publicada','reseñas publicadas','Colaborador de Guéliz']
 }[lang];
 const el=(tag,cls='',text='')=>{let e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e};
 const fmt=n=>new Intl.NumberFormat(lang).format(Math.max(0,Number(n)||0));
 const valid=h=>h&&/^[0-9a-f]{48}$/.test(h.ref||'')&&Number.isInteger(h.count)&&h.count>=0;
 function icon(){let s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');s.setAttribute('fill','none');s.setAttribute('stroke','currentColor');s.setAttribute('stroke-width','1.75');let p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d','M7 10v10H4V10h3Zm0 10h10.5a2 2 0 0 0 2-1.6l1.5-7A2 2 0 0 0 19 9h-5V5c0-1.7-1-2.5-2.4-2L7 10');p.setAttribute('stroke-linejoin','round');s.append(p);return s}
 function control(kind,item,place){
  let h=item?.helpful;if(!valid(h)||!['review','photo','question'].includes(kind)||!/^[a-z0-9-]+$/.test(place||''))return null;
  let root=el('div','impact-action'),b=el('button','impact-button'),label=el('span'),count=el('span','impact-count'),feedback=el('small','impact-feedback');feedback.setAttribute('role','status');
  b.type='button';b.append(icon(),label,count);root.append(b,feedback);
  function paint(){label.textContent=words[0];count.textContent=h.count?fmt(h.count):'';b.setAttribute('aria-pressed',String(!!h.voted));b.setAttribute('aria-label',(h.voted?words[1]:words[0])+(h.count?' · '+fmt(h.count):''));b.disabled=!!h.own;root.hidden=!!h.own&&!h.count;}
  let busy=false;
  async function submit(){
   if(busy||h.own)return;const c=window.GuelizCommunity;if(!c)return;
   await c.ready;if(busy)return;if(!c.user){c.signIn(()=>{if(c.user)submit()});return}
   busy=true;b.disabled=true;feedback.textContent='';
   try{let payload={ref:h.ref,helpful:!h.voted};if(kind!=='review')payload.id=item.id;let d=await c.api('places/'+encodeURIComponent(place)+'/helpful/'+kind,'POST',payload);if(!valid(d.helpful))throw Error('invalid');h=d.helpful;item.helpful=h;}
   catch(_){feedback.textContent=words[2]}
   finally{busy=false;paint()}
  }
  b.addEventListener('click',submit);paint();return root;
 }
 function recognition(n){
  if(!Number.isInteger(n)||n<1)return null;
  let s=el('small','impact-contributor',words[12]+' · '+fmt(n)+' '+words[n===1?10:11]);return s;
 }
 function summary(d){
  if(!d||!['reviews','photos','questions'].every(k=>Number.isInteger(d[k])&&d[k]>=0))return null;
  let box=el('section','impact-summary'),heading=el('h2','member-section-title',words[3]),stats=el('div','impact-stats');box.append(heading);
  for(const [i,k] of ['reviews','photos','questions'].entries()){let x=el('div','impact-stat');x.append(el('strong','',fmt(d[k])),el('span','',words[i+4]));stats.append(x)}
  box.append(stats);const first={fr:'Un premier avis, une photo ou une question peut être utile à un autre visiteur de Guéliz.',en:'Your first review, photo or question could help someone else discover Guéliz.',ar:'قد يساعد أول تقييم أو صورة أو سؤال منك شخصاً آخر على اكتشاف جليز.',es:'Tu primera reseña, foto o pregunta puede ayudar a otra persona a descubrir Guéliz.'}[lang];box.append(el('p','member-meta',d.reviews+d.photos+d.questions>0?words[7]:first));return box;
 }
 function preferences(d,save){
  if(!d||typeof d.showReviewCount!=='boolean')return null;
  let box=el('section','impact-pref'),label=el('label','impact-pref-label'),input=el('input');input.type='checkbox';input.checked=d.showReviewCount;label.append(input,el('span','',words[8]));box.append(label,el('p','member-meta',words[9]));
  input.addEventListener('change',()=>{input.disabled=true;Promise.resolve(save(input.checked)).finally(()=>{input.disabled=false})});return box;
 }
 window.GuelizImpact=Object.freeze({control,recognition,summary,preferences});
})();
