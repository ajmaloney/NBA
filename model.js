// V3 uses the same season arrays as V2. All dates are season-ending years.
const cats=['Peak dominance','Career value','Playoffs','Offense','Defense','Honors','Championships','Longevity'];
const descs=['Best stretch and seven best seasons','Cumulative VORP and Win Shares','Impact, scoring, efficiency and volume','Scoring, creation, efficiency and OBPM','DBPM, defensive honors and historical proxies','MVP votes, All-NBA and All-Star selections','Title runs weighted by individual role','Productive seasons, games and minutes'];
const presets=[['Balanced',[20,15,20,12,10,10,8,5]],['Peak',[45,5,15,15,10,5,3,2]],['Longevity',[10,30,15,10,10,5,5,15]],['Winning',[10,10,30,10,10,5,22,3]],['Two-way',[15,10,15,22,22,8,4,4]]];
const total=a=>a.reduce((s,v)=>s+v,0);
const scale=(v,max,base=0)=>v==null?null:clamp(10*(v-base)/(max-base));
const volume=(v,max)=>v==null?null:clamp(10*Math.sqrt(Math.max(0,v)/max));
const bands=[[0,0],[.5,2],[.75,4],[.9,6],[.95,7.5],[.99,9],[.999,10],[1,10]];
function band(f){
 for(let i=1;i<bands.length;i++){
  const [a,b]=bands[i-1],[c,d]=bands[i];
  if(f<=c)return b+(d-b)*(f-a)/(c-a)
 }
 return 10
}
function percentile(arr,v){
 let lo=0,hi=arr.length;
 while(lo<hi){let i=(lo+hi)>>1;if(arr[i]<v)lo=i+1;else hi=i}
 let end=lo;while(arr[end]===v)end++;
 return band((lo+end)/(2*arr.length))
}
function prepare(players,impact){
 const years=new Map();
 for(const p of players)for(const r of p.rs){
  if(!years.has(r[0]))years.set(r[0],[]);
  years.get(r[0]).push(r);
  r.rapm=impact[r[0]]?.ratings[p.id]??null;
  const per36=i=>ratio(r[i],r[3],36);
  r.input=[r[6],r.rapm,r[35],per36(12),per36(14),r[9]==null?null:r[9]-r[10],r[36],ratio(r[11],r[3],48),r[23],ratio(r[25],r[21],36),r[26]==null?null:r[26]-r[10],r[4]];
 }
 const bounds=[[-2,12],[-3,7],[-2,10],[6,33],[0,11],[-.08,.1],[-2,4],[0,.12],[-2,12],[6,33],[-.08,.1],[0,20]];
 for(const rows of years.values()){
  const refs=bounds.map((_,i)=>rows.filter(r=>(i>=8&&i<=10?r[21]>=100:r[3]>=800)&&r.input[i]!=null).map(r=>r.input[i]).sort((a,b)=>a-b));
  const champs=rows.filter(r=>r[33]);
  const high=Math.max(1,...champs.map(r=>r[21]||r[20]*30));
  const merit=r=>.55*(r[21]||r[20]*30)/high+.45*Math.min(1,Math.max(0,r[24]??r[22]*.55)/2.5);
  champs.sort((a,b)=>b[32]-a[32]||merit(b)-merit(a));
  for(const r of rows){
   const slot=champs.indexOf(r),share=(r[21]||r[20]*30)/high;
   r.credit=slot<0?(r[32]?.25:0):r[32]?1:share<.2?.05:share<.45?.15:slot===0?1:slot===1?.8:slot===2?.55:slot<5?.35:slot<8?.15:.05;
   r.raw=r.input.map((v,i)=>scale(v,bounds[i][1],bounds[i][0]));
   r.adjusted=r.input.map((v,i)=>v==null?null:refs[i].length>=10?percentile(refs[i],v):r.raw[i]);
  }
 }
}
function assess(p,adjusted,k){
 const rows=p.rows, mode=adjusted?'adjusted':'raw';
 const yearly=rows.map(r=>{
  const [bpm,rap,ob,pts,ast,ts,db,dws,pb,pp,pt,ws]=r[mode];
  const off=composite([ob,pts,ast,ts],[35,30,20,15]);
  const def=db??dws;
  const fallback=composite([off,def,ws],[45,25,30]);
  const impact=composite([bpm??fallback,rap,r[0]>=1956?scale(r[34],.8):null,scale(r[3]/r[19],37)],[55,15,15,15]);
  const po=composite([pb,pp,pt],[55,30,15]);
  return {year:r[0],off,def,impact,po,r}
 });
 let best=null,window=[];
 for(let i=0;i+k<=yearly.length;i++){
  const part=yearly.slice(i,i+k);
  if(part.at(-1).year-part[0].year!==k-1||part.some(t=>t.r[3]<800))continue;
  const v=total(part.map(t=>t.impact))/k;
  if(best==null||v>best){best=v;window=part.map(t=>t.r)}
 }
 const prime=yearly.filter(t=>t.r[3]>=800).sort((a,b)=>b.impact-a.impact).slice(0,7);
 const primeScore=total(prime.map(t=>t.impact))/7;
 const peak=composite([best,primeScore],[70,30]);
 const mean=(key,col=3)=>composite(yearly.map(t=>t[key]),rows.map(r=>r[col]||0));
 const complete=(i,m)=>rows.every(r=>!r[m]||r[i]!=null);
 const career=composite([complete(7,3)?volume(p.vorp,145):null,volume(p.ws,270)],[65,35]);
 const poRate=mean('po',21);
 const play=composite([poRate,complete(24,21)?volume(p.poVorp,30):volume(p.poWS,50)],[60,40]);
 const playoffs=p.poM?play*Math.min(1,Math.sqrt(p.poM/1800)):0;
 const off=mean('off'),[mvp,dpoy,nba,allD,stars]=p.honors;
 const defense=composite([mean('def'),p.end>=1969?volume(3*dpoy+allD,15):null],[70,30]);
 const honors=volume(3*mvp+5*p.mvpShare+2*nba+.5*stars,95);
 const credits=total(rows.map(r=>r.credit));
 const titles=volume(credits,6);
 const productive=yearly.filter(t=>t.r[3]>=800&&t.impact>=4).length;
 const longevity=composite([scale(productive,15),scale(p.games,1500),scale(p.minutes,54000)],[50,25,25]);
 const covered=col=>total(rows.filter(r=>r[col]!=null).map(r=>r[3]||0))/(p.minutes||1);
 const rapCoverage=covered('rapm'),bpmCoverage=covered(6);
 const dataQuality=p.minCoverage<90||bpmCoverage<.5?'Limited':bpmCoverage<.95||rapCoverage<.75?'Partial':'High';
 return {...p,yearly,prime:prime.map(t=>t.year),primeScore,best,productive,credits,rapCoverage,rapm:weighted(rows,'rapm'),dataQuality,
 peak:weighted(window,5),peakStart:window[0]?.[0],peakEnd:window.at(-1)?.[0],peakBpm:weighted(window,6),peakVorp:sum(window,7),peakMin:sum(window,3),
 ratings:[peak,career,playoffs,off,defense,honors,titles,longevity]};
}
function order(rows,w){
 const ranked=rows.map(p=>({p,value:composite(p.ratings,w)})).sort((a,b)=>(b.value??-1)-(a.value??-1)||a.p.name.localeCompare(b.p.name));
 let rank=null;
 return ranked.map(({p,value},i)=>{
  if(!i||Math.abs(value-ranked[i-1].value)>1e-8)rank=i+1;
  return {p,rank:value==null?null:rank,score:value==null?null:value*10}
 })
}
let cacheKey='',summaries=[];
function rankPlayers(players,w,age,k,adjusted){
 const key=[age,k,adjusted].join('/');
 if(cacheKey!==key){
  const base=players.map(p=>summarize(p,age,k)).filter(Boolean);
  const legacy=new Map(order(base,[25,25,20,15,15]).map(x=>[x.p.id,x.rank]));
  summaries=base.map(p=>assess(p,adjusted,k));
  for(const p of summaries){p.legacy=legacy.get(p.id);p.ranges=[]}
  for(const [,weights] of presets)for(const x of order(summaries,weights))x.p.ranges.push(x.rank);
  for(const p of summaries)p.spread=Math.max(...p.ranges)-Math.min(...p.ranges);
  cacheKey=key
 }
 return order(summaries,w).map(({p,rank,score})=>{
  const den=total(w.map((v,i)=>p.ratings[i]==null?0:v));
  p.pointsByCat=p.ratings.map((v,i)=>den&&v!=null?10*v*w[i]/den:null);
  p.coverage=total(w)?100*den/total(w):0;p.score=score;p.rank=rank;
  return p
 })
}
