// The page's search. It must give the same answers as src/sewer_groundwater (places.py and tool.py); tests/test_page.py compares the two.
const POSTCODE=/^([A-Z]{1,2}\d[A-Z\d]?)\s*(\d[A-Z]{2})$/,PART=/^[A-Z]{1,2}\d[A-Z\d]?(\s+\d)?$/;
// One decimal, halves up, as model.tenth
const tenth=v=>(Math.floor(v*10+.5+1e-9)/10).toFixed(1);
const plain=s=>s.toLowerCase().replace(/['’.]/g,'').replace(/[-/]/g,' ').split(/\s+/).filter(Boolean).join(' ');

// Look: {sectors:[...], bytes: Uint8Array of int16 count, int16 ending, int32 de, int32 dn (one value per sector, then one per postcode)}
function postcodes(sectors,bytes){
  const b=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.length),n=sectors.length,total=(b.byteLength-4*n)/10;
  const de=new Int32Array(b,0,total),dn=new Int32Array(b,4*total,total),count=new Int32Array(b,8*total,n),ending=new Int16Array(b,8*total+4*n,total);
  const start=new Int32Array(n+1),at=new Map();
  for(let i=0;i<n;i++){start[i+1]=start[i]+count[i];at.set(sectors[i],i)}
  for(let i=1;i<total;i++){de[i]+=de[i-1];dn[i]+=dn[i-1]}
  return pc=>{const i=at.get(pc.slice(0,-2));if(i===undefined)return null;
    const want=(pc.charCodeAt(pc.length-2)-65)*26+pc.charCodeAt(pc.length-1)-65;
    for(let k=start[i];k<start[i+1];k++)if(ending[k]===want)return{e:de[k]*50,n:dn[k]*50};return null}}

// A postcode, a place or an overflow. Returns {place}, {overflow}, {choose:[...]} or {no:'why'}
function find(text,look,data){
  const t=text.replace(/’/g,"'").split(/\s+/).filter(Boolean).join(' '),up=t.toUpperCase();
  if(t.length<2)return{no:'Give a postcode, a place or an overflow.'};
  const id=data.at.get(up);if(id!==undefined)return{overflow:id};
  if(POSTCODE.test(up.replace(/\s/g,''))){const p=look.postcode(up.replace(/\s/g,''));
    return p?{place:{name:up,...p}}:{no:`${up} is not a postcode in England that we know. Wales, Scotland and Northern Ireland are not covered.`}}
  if(PART.test(up))return{no:`${up} is only part of a postcode and can cover many villages. Give the full postcode, such as SO20 6BE, or a place name.`};
  if(/^-?\d+(\.\d+)?[\s,]+-?\d+(\.\d+)?$/.test(t))return{no:'This page does not search by coordinates. Give a postcode or a village, or click a dot on the map.'};
  const c=t.indexOf(','),want=plain(c<0?t:t.slice(0,c)),where=c<0?'':t.slice(c+1).trim().toLowerCase();
  const P=look.places;let hit=[];
  P.name.forEach((n,i)=>{if(plain(n)===want&&(!where||(P.council[i]+' '+P.county[i]).toLowerCase().includes(where)))hit.push(i)});
  if(hit.length){hit.sort((a,b)=>P.size[a]-P.size[b]||a-b);
    if(hit.length>1&&(P.size[hit[0]]===P.size[hit[1]]||P.size[hit[0]]>1))return{choose:hit.slice(0,12).map(i=>({text:full(P,i),place:spot(P,i)})),matches:hit.length};
    return{place:spot(P,hit[0])}}
  const words=plain(t).split(' '),o=[];if(want.length>2)data.key.forEach((k,i)=>{if(words.every(w=>k.includes(w)))o.push(i)});
  if(o.length===1)return{overflow:o[0]};
  if(o.length)return{choose:o.slice(0,12).map(i=>({text:`${data.name[i]} (${data.id[i]})`,overflow:i})),matches:o.length};
  return{no:`No village, town or city in England is called ${t}, and no overflow has that name.`}}
const full=(P,i)=>P.council[i]===P.name[i]?P.name[i]:P.name[i]+', '+P.council[i]+(P.county[i]&&P.county[i]!==P.council[i]?', '+P.county[i]:'');
const spot=(P,i)=>({name:full(P,i),e:P.e[i],n:P.n[i]});

const ORDER=['groundwater','mixed','not clear','rain','hardly spills','no working record'];
// Overflows within km of a spot, those that go with groundwater first, then the nearest
function near(data,p,km){const r=[];
  for(let i=0;i<data.id.length;i++){const d=Math.hypot(data.e[i]-p.e,data.n[i]-p.n)/1000;if(d<=km)r.push([i,d])}
  return r.sort((a,b)=>data.behaviour[a[0]]-data.behaviour[b[0]]||a[1]-b[1])}

// The latest level against the levels at which the recorded long spills began, in the words of tool.compare. All in centimetres.
function compare(x,lowest,highest,starts,old=null){
  const age=old===null?'':` The reading is ${old<1?'less than a day':old===1?'1 day':old+' days'} old${old>7?', so the level can have moved since':''}.`;
  if(!starts)return'The level at the start of its long spills is not on record, so there is nothing to compare this with.'+age;
  const began=`in this record (${starts} ${starts===1?'start':'starts'} since January 2024).`,m=v=>v>=5?tenth(v/100)+' m':'less than 0.1 m';
  return(x<lowest?`That is ${m(lowest-x)} below the lowest level at which a long spill began ${began}`
    :x>highest?`That is ${m(x-highest)} above the highest level at which a long spill began ${began}`
    :`That is within the levels at which long spills began ${began}`)+age}

// National Grid to latitude and longitude, good to a few metres: enough to centre the map
function latlon(E,N){const a=6377563.396,b=6356256.909,F=.9996012717,p0=49*Math.PI/180,l0=-2*Math.PI/180,e2=1-b*b/a/a,n=(a-b)/(a+b);let p=p0,M=0;
  do{p+=(N+100000-M)/(a*F);const d=p-p0,s=p+p0;M=b*F*((1+n+5/4*n*n+5/4*n**3)*d-(3*n+3*n*n+21/8*n**3)*Math.sin(d)*Math.cos(s)+(15/8*n*n+15/8*n**3)*Math.sin(2*d)*Math.cos(2*s)-35/24*n**3*Math.sin(3*d)*Math.cos(3*s))}while(Math.abs(N+100000-M)>.001);
  const s=Math.sin(p),c=Math.cos(p),t=Math.tan(p),v=a*F/Math.sqrt(1-e2*s*s),r=a*F*(1-e2)/(1-e2*s*s)**1.5,h=v/r-1,x=E-400000;
  const la=p-t/(2*r*v)*x**2+t/(24*r*v**3)*(5+3*t*t+h-9*t*t*h)*x**4,lo=l0+x/(c*v)-x**3/(6*c*v**3)*(v/r+2*t*t)+x**5/(120*c*v**5)*(5+28*t*t+24*t**4);
  const A=6378137,B=6356752.3141,q=Math.sin(la),w=Math.cos(la),nu=a/Math.sqrt(1-e2*q*q),X=nu*w*Math.cos(lo),Y=nu*w*Math.sin(lo),Z=(1-e2)*nu*q,k=1-20.4894e-6,R=Math.PI/648000;
  const rx=.1502*R,ry=.247*R,rz=.8421*R,x2=446.448+X*k-Y*rz+Z*ry,y2=-125.157+X*rz+Y*k-Z*rx,z2=542.06-X*ry+Y*rx+Z*k,E2=1-B*B/A/A,g=Math.hypot(x2,y2);
  let f=Math.atan2(z2,g*(1-E2));for(let i=0;i<5;i++)f=Math.atan2(z2+E2*A/Math.sqrt(1-E2*Math.sin(f)**2)*Math.sin(f),g);return[f*180/Math.PI,Math.atan2(y2,x2)*180/Math.PI]}
if(typeof module!=='undefined')module.exports={tenth,plain,postcodes,find,near,compare,latlon};
