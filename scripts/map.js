// The page's map, panel and chart. DATA, map and L come from page.py; find, near and latlon from search.js.
const D=DATA.o,N=D.id.length,COLOUR=['#257de0','#00b894','#8d949c','#f47230','#c3c8cd','#4a4f55'],SIZE=[6,6,3.5,3,2.5,3];
D.at=new Map(D.id.map((v,i)=>[v,i]));D.key=D.name.map(plain);
const $=id=>document.getElementById(id),esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const num=v=>Number(v).toLocaleString('en-GB'),day0=Date.UTC(...DATA.first),dayText=t=>new Date(day0+t*864e5).toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});
const days=i=>D.longest[i]?`longest spill ${D.longest[i]} days`:'no long spill';
const dots=[],layer=L.layerGroup().addTo(map);
for(let i=N-1;i>=0;i--){const k=D.behaviour[i];dots[i]=L.circleMarker([D.lat[i],D.lon[i]],{radius:SIZE[k],weight:1,color:'#fff',fillColor:COLOUR[k],fillOpacity:.9})
  .bindTooltip(()=>`<b>${esc(D.name[i])}</b><br>${esc(ORDER[k])}, ${days(i)}`).on('click',()=>open(i))}
function show(){const s=$('show').value;layer.clearLayers();for(const k of [4,5,3,2,1,0])if(s==='all'||s==='named'||s.split(' ').map(Number).includes(k))for(let i=0;i<N;i++)if(D.behaviour[i]===k&&(s!=='named'||D.bore[i]>=0))layer.addLayer(dots[i])}
$('show').addEventListener('change',show);show();

let ring=null,pin=null,spotNow=null;
// The level in the borehole and the days of spill. Where no borehole can be named the chart is an illustration and says so.
function chart(i){const b=D.shown[i],named=D.bore[i]>=0;if(b<0)return'';const s=DATA.level[b],W=660,H=230,l=44,r=8,t=14,m=26,n=s.length;
  const v=s.filter(x=>x!==null),lo=Math.min(...v)/100,hi=Math.max(...v)/100,pad=(hi-lo)*.06||.1;
  const x=d=>l+(W-l-r)*d/(n-1),y=z=>t+(H-t-m)*(1-(z-lo+pad)/(hi-lo+2*pad));let g='';
  for(const [a,c] of D.runs[i])g+=`<rect x="${x(a).toFixed(1)}" y="${t}" width="${Math.max(1,x(a+c-1)-x(a)).toFixed(1)}" height="${H-t-m}" fill="#f47230" opacity=".28"/>`;
  const step=[.1,.2,.5,1,2,5,10,20,50].find(q=>(hi-lo)/q<=5)||100;for(let z=Math.ceil(lo/step)*step;z<=hi+1e-9;z+=step)g+=`<line x1="${l}" x2="${W-r}" y1="${y(z)}" y2="${y(z)}" stroke="#e3e5e8"/><text x="${l-6}" y="${y(z)+4}" text-anchor="end">${z.toFixed(step<1?1:0)}</text>`;
  for(const q of DATA.ticks)g+=`<text x="${x(q[0])}" y="${H-8}" text-anchor="${q[0]<20?'start':'middle'}">${q[1]}</text>`;
  let p='',pen=false;s.forEach((z,d)=>{if(z===null){pen=false;return}p+=(pen?'L':'M')+x(d).toFixed(1)+' '+y(z/100).toFixed(1);pen=true});
  return`<div class="chart">${named?'':`<p class="sub"><b>Illustration only.</b> The line is the level at ${esc(DATA.b.name[b])}, ${D.shownkm[i]} km away. It shows how groundwater moved in the area. We cannot say that this sewer follows this borehole.</p>`}<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Level in the borehole and the days of spill, January 2024 to October 2026">${g}<path d="${p}" fill="none" stroke="#257de0" stroke-width="2" stroke-linejoin="round"/><line id="cross" y1="${t}" y2="${H-m}" stroke="#191919" stroke-width="1" visibility="hidden"/><rect id="over" x="${l}" y="${t}" width="${W-l-r}" height="${H-t-m}" fill="transparent"/></svg><div id="read" class="read">Move over the chart for the figures of a day.</div>
  <div class="legend"><span><i style="background:#257de0;height:3px;vertical-align:4px"></i>Level in the borehole, metres above sea level</span><span><i style="background:#f47230;opacity:.35"></i>Days with 12 hours of spill or more</span></div></div>`}
function wire(i){const o=$('over');if(!o)return;const s=DATA.level[D.shown[i]],n=s.length,move=e=>{const b=o.getBoundingClientRect(),c=(e.touches?e.touches[0]:e).clientX,d=Math.max(0,Math.min(n-1,Math.round((c-b.left)/b.width*(n-1)))),X=44+(660-52)*d/(n-1);
    const k=$('cross');k.setAttribute('x1',X);k.setAttribute('x2',X);k.setAttribute('visibility','visible');const on=D.runs[i].some(([a,c])=>d>=a&&d<a+c);
    $('read').textContent=`${dayText(d)}: ${s[d]===null?'no reading':tenth(s[d]/100)+' m'}, ${on?'spilling 12 hours or more':'not spilling 12 hours'}.`};
  o.addEventListener('mousemove',move);o.addEventListener('touchstart',move,{passive:true});o.addEventListener('touchmove',move,{passive:true})}
const asked={};
function now(i){const b=D.bore[i],box=$('now');if(b<0||!box)return;const m=DATA.b.measure[b];
  (asked[m]=asked[m]||fetch(`https://environment.data.gov.uk/hydrology/id/measures/${m}/readings.json?_view=min&latest`).then(r=>r.ok?r.json():Promise.reject()).then(j=>(j.items||[]).filter(v=>v.value!=null).sort((p,q)=>p.dateTime<q.dateTime?1:-1)[0]||'none').catch(()=>null)).then(v=>{
    if(!$('now')||$('now').dataset.i!==String(i))return;const q=$('now');
    if(!v||v==='none'){q.textContent=v?'Now: the live service has no reading for this borehole. The record of past spills does not change.':'Now: the live service did not answer. The record of past spills does not change.';return}
    const age=(Date.now()-Date.parse(v.dateTime+'Z'))/864e5,when=new Date(v.dateTime+'Z').toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});
    if(age>21){q.textContent=`Now: not known. The last reading is from ${when}.`;return}
    const z=Math.round(v.value*100);q.innerHTML=`<b>Now:</b> ${tenth(z/100)} m on ${when}. `+compare(z,D.lowest[i],D.highest[i],D.starts[i],Math.max(0,Math.floor(age)))})}
function open(i,keep){const k=D.behaviour[i],b=D.bore[i],h=D.hours[i];
  let s=`<h3><i style="background:${COLOUR[k]}"></i>${esc(D.name[i])}</h3><p class="sub">${esc(D.id[i])}, ${esc(DATA.companies[D.company[i]])}, ${esc(DATA.councils[D.council[i]])}${D.river[i]?', spills to '+esc(D.river[i]):''}</p><p><b>${esc(DATA.words[k][0])}</b> ${esc(D.why[i])}</p>`;
  if(D.warning[i])s+=`<p class="warn">${esc(D.warning[i])}</p>`;
  if(b>=0)s+=`<p>Borehole that its long spills follow: <b>${esc(DATA.b.name[b])}</b>, ${D.km[i]} km away. ${esc(D.record[i])}</p><p id="now" data-i="${i}">Now: asking the live service.</p><p class="sub">${esc(D.sure[i])}</p>`;
  if(D.none[i])s+=`<p>${esc(D.none[i])}</p>`;s+=chart(i);
  if(D.long[i].length)s+=`<div class="wrap"><table class="long"><thead><tr><th>Long spill started</th><th>Stopped</th><th>Days</th>${b>=0?'<th>Level at start</th><th>At stop</th>':''}</tr></thead><tbody>${D.long[i].map(v=>`<tr><td>${dayText(v[0])}</td><td>${v[4]?'still on':dayText(v[0]+v[1]-1)}</td><td>${v[1]}</td>${b>=0?`<td>${v[2]===null?'-':tenth(v[2]/100)+'&nbsp;m'}</td><td>${v[3]===null?'-':tenth(v[3]/100)+'&nbsp;m'}</td>`:''}</tr>`).join('')}</tbody></table></div>`;
  s+=`<p class="sub">Hours of spill: 2024: ${num(h[0])}, 2025: ${num(h[1])}, 2026 to October: ${num(h[2])}.${D.says[i]>=0?` Reason the company gives in its 2025 return: ${esc(DATA.reasons[D.says[i]])}. ${esc(D.beside[i])}`:''}</p><p class="sub">${esc(DATA.note)}</p>`;
  $('one').innerHTML=s;$('one').hidden=false;wire(i);now(i);if(ring)ring.remove();ring=L.circleMarker([D.lat[i],D.lon[i]],{radius:12,weight:3,color:'#191919',fill:false,interactive:false}).addTo(map);
  if(!keep)map.setView([D.lat[i],D.lon[i]],Math.max(map.getZoom(),11));if(b>=0){if(pin)pin.remove();pin=L.marker([DATA.b.lat[b],DATA.b.lon[b]],{icon:L.divIcon({className:'bore',html:'<i></i>',iconSize:[14,14]})}).bindTooltip(`Borehole: ${esc(DATA.b.name[b])}`).addTo(map)}else if(pin){pin.remove();pin=null}}
function list(p){spotNow=p;const km=Number($('km').value),r=near(D,p,km),c=ORDER.map((w,k)=>[r.filter(v=>D.behaviour[v[0]]===k).length,w]).filter(v=>v[0]);
  let s=`<h3>${r.length} overflow${r.length===1?'':'s'} within ${km} km of ${esc(p.name)}</h3><p class="sub">${c.map(v=>`${v[0]} ${v[1]}`).join(', ')}${r.length?'. Choose one to see its record.':''}</p>`;
  if(!r.length){let b=0,d=1/0;for(let i=0;i<N;i++){const q=Math.hypot(D.e[i]-p.e,D.n[i]-p.n);if(q<d){d=q;b=i}}s+=`<p>The nearest is <button class="link" data-i="${b}">${esc(D.name[b])}</button>, ${tenth(d/1000)} km away.</p>`}
  s+=r.slice(0,40).map(([i,d])=>`<button class="row" data-i="${i}"><i style="background:${COLOUR[D.behaviour[i]]}"></i><span>${esc(D.name[i])}<small>${ORDER[D.behaviour[i]]}, ${days(i)}, ${tenth(d)} km</small></span></button>`).join('');
  if(r.length>40)s+=`<p class="sub">The first 40 are shown.</p>`;$('near').innerHTML=s;$('near').hidden=false;
  const c2=latlon(p.e,p.n);map.setView(c2,km<=3?13:km<=5?12:11);if(r.length&&D.behaviour[r[0][0]]<2)open(r[0][0],true);else $('one').hidden=true}
$('near').addEventListener('click',e=>{const b=e.target.closest('[data-i]');if(b)open(Number(b.dataset.i))});
let look=null;const ready=()=>look||(look=new Promise((ok,no)=>{const s=document.createElement('script');s.src='lookup.js';s.onload=async()=>{try{const u=Uint8Array.from(atob(LOOKUP.postcodes),c=>c.charCodeAt(0)),z=await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();ok({postcode:postcodes(LOOKUP.sectors,new Uint8Array(z)),places:LOOKUP.places})}catch(e){no(e)}};s.onerror=no;document.head.appendChild(s)}));
async function go(){const t=$('find').value,m=$('said');if(!t.trim()||t===last)return;last=t;m.textContent='Looking.';$('near').hidden=$('one').hidden=true;spotNow=null;let k;try{k=await ready()}catch(e){look=null;m.textContent='The list of postcodes and places did not load. Click a dot on the map instead.';return}
  const f=find(t,k,D);m.textContent='';if(f.no){m.textContent=f.no;return}if(f.overflow!==undefined){$('near').hidden=true;open(f.overflow);return}if(f.place){list(f.place);return}
  m.innerHTML=`${f.matches} match. Which one? `+f.choose.map((c,i)=>`<button class="link" data-c="${i}">${esc(c.text)}</button>`).join(' ');m.onclick=e=>{const c=e.target.closest('[data-c]');if(!c)return;const v=f.choose[c.dataset.c];m.textContent='';v.place?list(v.place):open(v.overflow)}}
let last='';$('go').addEventListener('click',()=>{last='';go()});$('find').addEventListener('change',go);$('km').addEventListener('change',()=>{if(spotNow)list(spotNow)});
