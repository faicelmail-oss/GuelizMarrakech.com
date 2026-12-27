(() => {
 "use strict";
 const request=document.querySelector("[data-private-services]");if(!request)return;
 const copy=JSON.parse(request.dataset.copy), $=id=>document.getElementById(id);
 const category=$("ps-category"),details=$("ps-details"),area=$("ps-area"),time=$("ps-time"),extra=$("ps-extra"),status=$("ps-status"),choices=[...request.querySelectorAll(".ps-service-choice")];
 function select(ix,focus=false){
   const f=copy.fields[ix-1];if(!f)return;
   category.value=String(ix);
   choices.forEach(button=>button.setAttribute("aria-pressed",String(Number(button.dataset.category)===ix)));
   $("ps-selection-title").textContent=copy.titles[ix-1];
   $("ps-description-label").textContent=f[1];
   $("ps-specific-label").textContent=f[2];
   details.placeholder=f[3];
   if(focus && matchMedia("(max-width:650px)").matches) {
      request.querySelector(".ps-request").scrollIntoView({block:"start",behavior:"smooth"});
      details.focus({preventScroll:true});
   }
 }
 choices.forEach(button=>button.addEventListener("click",()=>select(Number(button.dataset.category),true)));
 $("ps-prepare").addEventListener("click",()=>{
   const idx=Number(category.value);
   if(!idx||details.value.trim().length<10){status.textContent=copy.missing;(!idx?choices[0]:details).focus();return;}
   const name=copy.titles[idx-1],f=copy.fields[idx-1];
   const body=[copy.category+": "+name,f[1]+": "+details.value.trim()];
   if(extra.value.trim())body.push(f[2]+": "+extra.value.trim());
   if(area.value.trim())body.push(copy.location+": "+area.value.trim());
   if(time.value.trim())body.push(copy.timeline+": "+time.value.trim());
   status.textContent=copy.email_status;
   window.location.href="mailto:commercial@guelizmarrakech.com?subject="+encodeURIComponent(copy.subject+name)+"&body="+encodeURIComponent(body.join("\r\n"));
 });
 select(1);
})();
