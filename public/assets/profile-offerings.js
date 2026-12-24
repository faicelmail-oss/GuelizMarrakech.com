/* Only local, on-page search; the full selected catalogue is rendered as readable HTML. */
document.addEventListener('DOMContentLoaded',()=>{
  const section=document.getElementById('products-menu');
  const search=section?.querySelector('[data-offer-search]');if(!search)return;
  const normalize=s=>String(s||'').toLocaleLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
  search.addEventListener('input',()=>{
    const terms=normalize(search.value).split(/\s+/).filter(Boolean);let count=0;
    for(const group of section.querySelectorAll('[data-offer-group]')){
      let matches=0;const label=normalize(group.querySelector('h3')?.textContent);
      for(const row of group.querySelectorAll('.offer-row')){
        const hay=label+' '+normalize(row.textContent);
        const show=terms.every(term=>hay.includes(term));row.hidden=!show;if(show){matches++;count++;}
      }
      group.hidden=matches===0;
    }
    const empty=section.querySelector('[data-offer-empty]');if(empty)empty.hidden=count!==0;
  });
});
