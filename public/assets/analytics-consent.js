/* Guéliz Marrakech: basic consent mode. No Google script or request before permission. */
(function(){
 'use strict';
 const ID='G-K3SE4C06G2', KEY='gueliz.analytics.consent.v1', TTL=180*86400000;
 const current=document.currentScript;
 if(!current || document.getElementById('gueliz-cookie-panel')) return;
 const lang=(document.documentElement.lang||'fr').split('-')[0];
 const copy={
  fr:['Cookies et confidentialité','Nous utilisons des cookies facultatifs pour mesurer la fréquentation et améliorer votre expérience. Modifiez votre choix à tout moment.','Refuser','Accepter','En savoir plus','/cookies/'],
  en:['Cookies and privacy','We use optional cookies to measure site traffic and improve your experience. You can change your choice at any time.','Decline','Accept','Learn more','/en/cookies/'],
  ar:['ملفات الارتباط والخصوصية','نستخدم ملفات ارتباط اختيارية لقياس الزيارات وتحسين تجربتك. يمكنك تغيير اختيارك في أي وقت.','رفض','قبول','المزيد','/ar/cookies/'],
  es:['Cookies y privacidad','Usamos cookies opcionales para medir las visitas y mejorar tu experiencia. Puedes cambiar tu elección en cualquier momento.','Rechazar','Aceptar','Más información','/es/cookies/']
 }[lang] || ['Cookies and privacy','We use optional cookies to measure site traffic and improve your experience.','Decline','Accept','Learn more','/en/cookies/'];
 const canMeasure=current.dataset.measure==='yes' && location.origin==='https://guelizmarrakech.com' && !location.search && !location.hash;
 let loaded=false;
 function choice(){try{const p=JSON.parse(localStorage.getItem(KEY)||'null');return p&&['yes','no'].includes(p.value)&&Date.now()-p.at<TTL?p.value:null;}catch(e){return null;}}
 function remember(value){try{localStorage.setItem(KEY,JSON.stringify({value,at:Date.now()}));}catch(e){}}
 function clearCookies(){
  for(const name of document.cookie.split(';').map(c=>c.split('=')[0].trim()).filter(n=>n==='_ga'||n.startsWith('_ga_'))){
   for(const domain of ['', '; Domain=guelizmarrakech.com','; Domain=.guelizmarrakech.com'])
    document.cookie=name+'=; Max-Age=0; Path=/; Secure; SameSite=Lax'+domain;
  }
 }
 function cleanReferrer(){
  try{const u=new URL(document.referrer);return ['http:','https:'].includes(u.protocol)?u.origin+'/':'';}catch(e){return '';}
 }
 function start(){
  if(!canMeasure||loaded) return;
  loaded=true;
  window['ga-disable-'+ID]=false;
  window.dataLayer=window.dataLayer||[];
  function gtag(){window.dataLayer.push(arguments);}
  window.gtag=gtag;
  gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
  gtag('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
  gtag('js',new Date());
  // Strip every query parameter, fragment, and referrer path; never send account/form IDs.
  const page=location.origin+location.pathname,ref=cleanReferrer();
  gtag('config',ID,{send_page_view:false,page_location:page,page_referrer:ref,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_domain:'guelizmarrakech.com',cookie_expires:15552000,cookie_update:false});
  gtag('event','page_view',{page_location:page,page_referrer:ref,page_title:document.title});
  const script=document.createElement('script');
  script.async=true;script.referrerPolicy='no-referrer';script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(ID);
  document.head.appendChild(script);
 }
 let panel;
 function dismiss(){if(panel){panel.remove();panel=null;}}
 function setConsent(value){
  remember(value);dismiss();
  if(value==='yes')start();
  else{
   window['ga-disable-'+ID]=true;clearCookies();
   // On withdrawal reload the page to unload a previously active analytics tag.
   if(loaded)location.reload();
  }
 }
 function button(label,value){const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',()=>setConsent(value));return b;}
 function show(){
  if(panel)return;
  panel=document.createElement('section');panel.id='gueliz-cookie-panel';panel.className='gueliz-cookie-panel';
  panel.setAttribute('role','region');panel.setAttribute('aria-labelledby','gueliz-cookie-title');
  const content=document.createElement('div');content.className='gueliz-cookie-content';
  const heading=document.createElement('h2');heading.id='gueliz-cookie-title';heading.textContent=copy[0];
  const p=document.createElement('p');p.textContent=copy[1]+' ';
  const a=document.createElement('a');a.textContent=copy[4];a.href=copy[5];p.appendChild(a);
  content.append(heading,p);
  const actions=document.createElement('div');actions.className='gueliz-cookie-actions';
  actions.append(button(copy[2],'no'),button(copy[3],'yes'));
  panel.append(content,actions);document.body.appendChild(panel);
 }
 for(const element of document.querySelectorAll('[data-cookie-preferences]'))element.addEventListener('click',show);
 const saved=choice();
 if(saved==='yes')start();else if(saved==='no')clearCookies();else if(canMeasure)show();
})();
