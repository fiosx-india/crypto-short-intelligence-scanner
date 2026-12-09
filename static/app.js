const cards=document.getElementById("cards");
const statusEl=document.getElementById("status");
const dot=document.getElementById("dot");
const last=document.getElementById("lastScan");
const count=document.getElementById("marketCount");
const btn=document.getElementById("scanBtn");
function render(items){
 if(!items?.length){cards.innerHTML='<div class="empty">No candidates currently meet both conditions (sell-side taker dominance and rising open interest). Try another scan later.</div>';return;}
 cards.innerHTML=items.map((x,i)=>'<article class="candidate"><div class="candidateTop"><span class="rank">RANK #'+(i+1)+'</span><span class="score">'+x.score+' <small>/ 100</small></span></div><div class="symbol">'+x.symbol+'</div><div class="metrics"><div class="metric"><span>Taker sell share</span><b>'+x.sell_share+'%</b></div><div class="metric"><span>Open interest · 5m</span><b>+'+x.oi_change+'%</b></div><div class="metric"><span>24h price change</span><b>'+x.price_change_24h+'%</b></div><div class="metric"><span>Funding rate</span><b>'+x.funding_rate_pct+'%</b></div></div><div class="reasons">'+x.evidence.map(e=>'<div>• '+e+'</div>').join('')+'</div></article>').join('');
}
async function refresh(){
 try{
  const [top,status]=await Promise.all([fetch('/api/top5').then(r=>r.json()),fetch('/api/status').then(r=>r.json())]);
  render(top.top5); statusEl.textContent=status.status==='ready'?'Scanner online':status.status;
  dot.style.background=status.status==='ready'?'#40d69b':'#e0a43a';
  last.textContent=status.last_scan?'Last scan: '+new Date(status.last_scan).toLocaleString():(status.last_error||'Waiting for first scan');
  count.textContent=(status.markets_scanned||0)+' markets scanned';
 }catch(e){statusEl.textContent='Connection issue';dot.style.background='#ed7777';}
}
btn.addEventListener('click',async()=>{btn.disabled=true;btn.textContent='Scanning…';try{await fetch('/api/scan',{method:'POST'});await refresh();}finally{btn.disabled=false;btn.textContent='Scan now ↻';}});
refresh();setInterval(refresh,10000);
