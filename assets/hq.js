const clock=document.querySelector('#sg-clock');
const tick=()=>{clock.textContent=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Singapore',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date())};
tick();setInterval(tick,15000);
const input=document.querySelector('#archive-search'),rows=[...document.querySelectorAll('.archive-row')],count=document.querySelector('#archive-count');
function filter(){const q=input.value.trim().toLowerCase();let n=0;for(const row of rows){row.hidden=!(row.textContent.toLowerCase().includes(q)||row.querySelector('time')?.dateTime.includes(q));if(!row.hidden)n++}count.textContent=n+' of '+rows.length+' editions';}
input.addEventListener('input',filter);filter();
