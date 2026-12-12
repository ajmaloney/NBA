// Run node verify.cjs after changing the scoring model or data.
const fs=require('node:fs'), assert=require('node:assert/strict')
process.chdir(__dirname)
const script=fs.readFileSync('index.html','utf8').split('<script>').at(-1).split('async function start')[0]
const model=fs.readFileSync('model.js','utf8')
const {prepare,rankPlayers,presets}=new Function(script+model+';return {prepare,rankPlayers,presets}')()
const players=require('./players.json').players
assert.equal(new Set(players.map(p=>p.id)).size,1924)
prepare(players,require('./impact.json'))
for(const adjusted of [true,false]){
 for(const [age,k] of [[99,3],[22,1],[99,5],[19,3]]){
  for(const [i,[name,w]] of presets.entries()){
   const result=rankPlayers(players,w,age,k,adjusted)
   if(age===99)assert.equal(result.length,1924)
   for(const [j,p] of result.entries()){
    assert(p.ratings.length===8&&p.ratings.every(v=>Number.isFinite(v)&&v>=0&&v<=10),p.name)
    assert(Math.abs(p.pointsByCat.reduce((s,v)=>s+v,0)-p.score)<1e-7)
    assert(p.rank===p.ranges[i])
    assert(!j||result[j-1].score>=p.score)
    assert(age===99||p.rows.every(r=>r[1]<=age))
    assert(p.peakStart==null||p.peakEnd-p.peakStart===k-1)
   }
   if(age===99&&k===3)console.log(adjusted?'Era':'Raw',name,result[0].name,result[0].score.toFixed(2))
  }
 }
}
