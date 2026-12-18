import {channels,topics,sgDate,check,https} from './model.mjs';
import {marketDesks,sectors} from './market-read.mjs';

const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const href=a=>'reports/'+a.id+'/';
const anchor=(url,label,cls='')=>'<a'+(cls?' class="'+cls+'"':'')+' href="'+esc(url)+'">'+esc(label)+'</a>';
const format=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Singapore',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false});
const cutoff=a=>format.format(new Date(a.cutoff_at))+' SGT';
const list=items=>'<ul class="list">'+items.join('')+'</ul>';
const empty='<p class="fine">Awaiting reviewed coverage. This does not mean no events occurred.</p>';
const article=a=>'<li>'+anchor(href(a),a.title,'title')+'<small>Evidence cutoff: '+esc(cutoff(a))+'</small><p>'+esc(a.summary)+'</p></li>';
const stat=(name,value,detail,cls='')=>'<div class="stat"><small>'+esc(name)+'</small><strong class="'+cls+'">'+esc(value)+'</strong><small>'+esc(detail)+'</small></div>';
export function dashboard(html,issues,articles,promo,now) {
  const ordered=[...articles].sort((a,b)=>Date.parse(b.cutoff_at)-Date.parse(a.cutoff_at)||a.id.localeCompare(b.id));
  const latest=issues.find(i=>i.path==='issues/'+i.date.replaceAll('-','/')+'/')??issues[0];
  const digest=latest.telegram;
  const reads=ordered.filter(a=>a.market_read&&['market-open','market-close'].includes(a.format));
  const desks=Object.keys(marketDesks);
  const latestByDesk=Object.fromEntries(desks.map(k=>[k,reads.find(a=>a.market_read.market===k)]));
  const sessions=desks.map(k=>{
    const row=fmt=>{const a=reads.find(a=>a.market_read.market===k&&a.format===fmt);return a?'<a href="'+esc(href(a))+'">'+(fmt==='market-open'?'Opening read':'Closing read')+'<small>'+esc(a.market_read.session_date)+' · '+esc(cutoff(a))+'</small></a>':'<p class="fine">'+(fmt==='market-open'?'Opening':'Closing')+' read unavailable</p>';};
    return '<article class="session"><h3>'+anchor('lighthouse/'+k+'/',marketDesks[k].name)+'</h3>'+row('market-open')+row('market-close')+'</article>';
  }).join('');
  const cell=(sector,k)=>{
    const a=latestByDesk[k],row=a?.market_read.sectors.find(s=>s.sector===sector);
    if(!row)return '<td class="none" title="Awaiting scan">—</td>';
    const reviewed=row.status==='reviewed',label=reviewed?'Sourced observation':'Data incomplete';
    return '<td><a class="'+(reviewed?'ok':'gap')+'" href="'+esc(href(a))+'" aria-label="'+esc(marketDesks[k].name+' '+sector+': '+label+', '+cutoff(a))+'">'+(reviewed?'●':'○')+'</a></td>';
  };
  const table='<div class="table-scroll" role="region" aria-label="Sector coverage table" tabindex="0"><table class="coverage"><thead><tr><th scope="col">Sector</th>'+desks.map(k=>'<th scope="col">'+esc(k==='singapore'?'SG':marketDesks[k].name)+(latestByDesk[k]?'<time>'+esc(latestByDesk[k].market_read.session_date.slice(5))+'</time>':'')+'</th>').join('')+'</tr></thead><tbody>'+sectors.map(s=>'<tr><th scope="row">'+anchor('sectors/'+s.toLowerCase().replaceAll(' ','-')+'/',s)+'</th>'+desks.map(k=>cell(s,k)).join('')+'</tr>').join('')+'</tbody></table></div>';
  const evening=ordered.find(a=>a.format==='evening-brief');
  const intel=list(Object.entries(channels).filter(([k])=>k!=='markets').map(([k,c])=>{
    const a=ordered.find(a=>a.channel===k);
    return '<li><small>'+anchor('channels/'+k+'/',c.name)+'</small>'+(a?anchor(href(a),a.title,'title')+'<small>Evidence cutoff: '+esc(cutoff(a))+'</small>':'<p>Awaiting reviewed coverage</p>')+'</li>';
  }));
  const sg=list(Object.entries(topics).map(([k,t])=>{const a=ordered.find(a=>a.regions.includes('singapore')&&a.topics.includes(k));return '<li><small>'+anchor('singapore/#'+k,t)+'</small>'+(a?anchor(href(a),a.title,'title')+'<small>Evidence cutoff: '+esc(cutoff(a))+'</small>':'<p>Awaiting reviewed coverage</p>')+'</li>';}));
  const headlines=(digest?.headlines??[]).slice(0,4).map(h=>'<li><b>'+esc(h.title)+'</b><small>'+esc(h.date)+'</small><p>'+esc(h.context)+'</p>'+(https(h.source)?anchor(h.source,'Primary or cited source →'):'')+'</li>');
  const stats='<div class="stats">'+stat('Latest daily edition',latest.date,latest.date===sgDate(now)?'Published today (SGT)':'Earlier edition · check date')+stat('Daily edition status',/^data incomplete/i.test(latest.status)?'Data incomplete':'Published','See full issue for qualifications','warn')+stat('Reviewed reports',articles.length,'Public report archive')+stat('Market desks',desks.length,'11 sector groups per market')+'</div>';
  const blocks={
    'hq-stats':stats,
    'hq-digest':(digest?.delivery_notice?'<p class="fine">'+esc(digest.delivery_notice)+'</p>':'')+(digest?.summary?'<p class="digest">'+esc(digest.summary)+'</p>':'')+list(headlines)+(digest?.market_note?'<p class="fine">'+esc(digest.market_note)+'</p>':''),
    'hq-sessions':'<div class="session-grid">'+sessions+'</div>',
    'hq-sectors':table,
    'hq-evening':evening?list([article(evening),...evening.watchpoints.slice(0,3).map(w=>'<li><small>Watchpoint · review by '+esc(w.due_at)+'</small><b>'+esc(w.signal)+'</b></li>')]):empty,
    'hq-intel':intel,'hq-sg':sg,
    'hq-research':(evening?.evening_brief?.redl?.length?'<details class="filings"><summary>Latest REDL filing watch · '+esc(cutoff(evening))+'</summary>'+list(evening.evening_brief.redl.map(r=>'<li><p>'+esc(r.outcome)+'</p></li>'))+'<p class="fine">Delayed disclosures, not live trading activity. '+anchor(href(evening),'Read source-linked filing interpretations →')+'</p></details>':'<p class="fine">No evening REDL filing watch published.</p>')+'<p class="fine">'+esc(promo.offers.length)+' offer records · '+esc(promo.cards.length)+' card comparisons. Check current validity before use.</p>',
    'hq-reports':ordered.length?list(ordered.slice(0,5).map(article)):empty
  };
  for(const [marker,value] of Object.entries(blocks)){const key='<!-- '+marker+' -->';check(html.split(key).length===2,'Expected exactly one dashboard marker: '+key);html=html.replace(key,()=>value);}
  return html;
}
