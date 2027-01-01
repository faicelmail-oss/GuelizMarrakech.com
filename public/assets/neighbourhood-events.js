/* Classify by Marrakech calendar day, including the final advertised day. */
(() => {
  const groups = Object.fromEntries([...document.querySelectorAll('[data-event-group]')].map(e => [e.dataset.eventGroup,e]));
  if (!groups.current || !groups.upcoming || !groups.archive) return;
  const formatter=new Intl.DateTimeFormat('en-CA',{timeZone:'UTC',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  function refresh() {
    const parts=Object.fromEntries(formatter.formatToParts(new Date()).map(x=>[x.type,x.value]));
    const today=[parts.year,parts.month,parts.day].join('-');
    const items=[...document.querySelectorAll('.nh-event[data-start][data-end]')];
    const by={current:[],upcoming:[],archive:[]};
    const time=parts.hour+':'+parts.minute;
    for (const x of items) {
      const cutoff=x.dataset.endTime||x.dataset.discoveryEndTime;
      const after=x.dataset.end<today || (x.dataset.end===today && cutoff && time>=cutoff);
      const before=x.dataset.start>today || (x.dataset.start===today && x.dataset.startTime && time<x.dataset.startTime);
      by[after?'archive':before?'upcoming':'current'].push(x);
    }
    for(const key of Object.keys(by)){
      const list=by[key];
      list.sort((a,b)=>key==='archive'?b.dataset.start.localeCompare(a.dataset.start):key==='current'?a.dataset.end.localeCompare(b.dataset.end):a.dataset.start.localeCompare(b.dataset.start));
      const container=groups[key].querySelector('.nh-event-list');
      for(const x of list) container.append(x);
      groups[key].querySelector('.nh-empty').hidden=!!list.length;
    }
  }
  refresh();
  setInterval(refresh,60000);
})();
