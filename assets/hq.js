const clock=document.querySelector('#device-clock'),zone=document.querySelector('#device-zone');
function tick(){
  const now=new Date();
  if(clock)clock.textContent=new Intl.DateTimeFormat('en-GB',{hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(now);
  if(zone)zone.textContent=new Intl.DateTimeFormat('en-GB',{timeZoneName:'short'}).formatToParts(now).find(p=>p.type==='timeZoneName')?.value+' · device time';
  const notice=document.querySelector('#maintenance-notice');if(notice)notice.hidden=now>=new Date('2026-12-28T00:00:00+08:00');
}
tick();setInterval(tick,1000);document.addEventListener('visibilitychange',tick);window.addEventListener('pageshow',tick);window.addEventListener('focus',tick);
const input=document.querySelector('#archive-search'),rows=[...document.querySelectorAll('.archive-row')],count=document.querySelector('#archive-count');
function filter(){const q=input.value.trim().toLowerCase();let n=0;for(const row of rows){row.hidden=!(row.textContent.toLowerCase().includes(q)||row.querySelector('time')?.dateTime.includes(q));if(!row.hidden)n++}count.textContent=n+' of '+rows.length+' editions';}
if(input&&count){input.addEventListener('input',filter);filter();}
