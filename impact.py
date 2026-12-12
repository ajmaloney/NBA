"""Rebuild impact.json with Python, numpy, duckdb and curl. Optionally pass a rotation cache directory."""
import os,sys,csv,json,re,unicodedata,subprocess,tempfile
from pathlib import Path
import numpy as np,duckdb
root=Path(__file__).resolve().parent
tmp=tempfile.TemporaryDirectory()
cache=Path(sys.argv[1] if len(sys.argv)>1 else tmp.name)
cache.mkdir(exist_ok=True)
def load(url,file):
 if not file.exists():subprocess.run(['curl','-fsSL','--retry','3',url,'-o',str(file)],check=True)
load('https://raw.githubusercontent.com/piblop/nba-history-explorer/82d835cac6f6280d88fef54a524aac470ca1c16a/data/nba_players.csv',cache/'names.csv')
def key(n):
 return re.sub('(jr|sr|iii|ii|iv)$','',re.sub('[^a-z]','',unicodedata.normalize('NFD',n.lower().replace('ı','i'))))
names={(int(r['season']),r['player_id']):key(r['player']) for r in csv.DictReader(open(cache/'names.csv')) if r['season_type']=='Regular season'}
pool={}
for p in json.load(open(root/'players.json'))['players']:
 for r in p['rs']:pool.setdefault((r[0],key(p['name'])),[]).append((p['id'],r[3]))
out={}
db=duckdb.connect(config={'threads':2})
for y in range(1997,2027):
 file=cache/str(y)
 load(f'https://basketball-data.billmill.org/nba/stats/game_rotations/season={y}/data.parquet',file)
 db.execute("create or replace temp table s as select * from read_parquet(?) where matches_box_score and game_id like '002%'",[str(file)])
 games=db.execute('select count(distinct game_id) from s').fetchone()[0]
 # The response is margin per 48, weighted by elapsed minutes. X'Wy
 # is the recorded player +/- times 48. X'WX is signed shared time.
 rows=db.execute('select player_id,sum(plus_minus),sum(out_time-in_time)/60 from s group by player_id order by player_id').fetchall()
 idx={v[0]:i for i,v in enumerate(rows)}
 gram=np.eye(len(rows))*1500
 for a,b,m in db.execute('''select a.player_id,b.player_id,sum((least(a.out_time,b.out_time)-greatest(a.in_time,b.in_time))*
 case when a.team_id=b.team_id then 1 else -1 end)/60 from s a join s b using(game_id)
 where a.in_time<b.out_time and b.in_time<a.out_time group by 1,2''').fetchall():gram[idx[a],idx[b]]+=m
 scores=np.linalg.solve(gram,np.array([r[1]*48 for r in rows],float))
 result={}
 for (i,pm,m),v in zip(rows,scores):
  match=pool.get((y,names.get((y,i))),[])
  if len(match)!=1:continue
  pid,minutes=match[0]
  if m>=500 and .75*minutes<=m<=minutes+4:result[pid]=round(float(v),3)
 print(y,games,len(result),sorted(result,key=result.get,reverse=True)[:3],flush=True)
 if games>=.75*{1999:725,2012:990,2020:1059,2021:1080}.get(y,1230 if y>=2005 else 1189):out[y]=dict(games=games,ratings=result)
json.dump(out,open(root/'impact.json','w'),sort_keys=True,separators=(',',':'))
