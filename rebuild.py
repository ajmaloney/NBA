"""Run python3 rebuild.py with curl available to recreate the 2025-26 snapshot.
The 200-player archive supplies column names, source links and historical Finals
MVP flags only. Eligibility is computed from the full regular-season files.
2026 supplements come from https://pr.nba.com/voting-results-2025-26-nba-regular-season-awards/
"""
import os,tempfile
ROOT=os.path.dirname(os.path.abspath(__file__))
work=tempfile.TemporaryDirectory()
os.chdir(work.name)
REVISIONS={'sumitrodatta': '2193619c0ebb671b8a3ce495edfbeaa666726e5c', 'skerk001': '387b06c2580f678f048ab6a33b5ebdaee9b5d299', 'piblop': '82d835cac6f6280d88fef54a524aac470ca1c16a'}
import subprocess,json,concurrent.futures
def get(t):
 repo,path=t
 sha=REVISIONS[repo.split('/')[0]]
 url=f'https://raw.githubusercontent.com/{repo}/{sha}/{path}'
 subprocess.run(['curl','-fsSL','--retry','3',url.replace(' ','%20'),'-o',path.split('/')[-1]],check=True)
with concurrent.futures.ThreadPoolExecutor(12) as pool:
 list(pool.map(get,[('sumitrodatta/bball-reference-datasets','Data/'+n+'.csv') for n in ['Advanced','Player Totals','Player Award Shares','End of Season Teams','All-Star Selections','Team Totals']]+[('skerk001/reign-web','public/data/seasons_'+n+'.json') for n in ['classic','legacy','modern','pioneer']]+[('piblop/nba-history-explorer','data/nba_players.csv')]))

import csv,json,collections as c,unicodedata,re,glob
def norm(n):
 return re.sub('(jr|sr|iii|ii|iv)$','',re.sub('[^a-z]','',unicodedata.normalize('NFD',n.lower()).replace('ć','c').replace('ø','o').replace('ı','i')))
def rows(file):
 for r in csv.DictReader(open(file+'.csv')):
  y=int(r['season'])
  if y<=2026 and r.get('lg','NBA') in ('NBA','BAA'):yield y,r
def num(x):
 if x in (None,'NA',''):return None
 return float(x) if '.' in x else int(x)
def vals(r,s):return [num(r[k]) for k in s.split()]
def read(file):
 a={}
 for y,r in rows(file):
  k=y,r['player_id']
  if k not in a or r['team'].endswith('TM'):a[k]=r
 return a
advanced=read('Advanced');totals=read('Player Totals')
league=c.defaultdict(list)
for y,r in rows('Team Totals'):league[y].append(r)
def ts(y):
 t=[a for a in league[y] if 'NA' not in [a['pts'],a['fga'],a['fta']]];s=lambda k:sum(int(a[k]) for a in t)
 return round(s('pts')/(2*(s('fga')+.44*s('fta'))),5)
aw=c.defaultdict(lambda:[0]*8)
for y,r in rows('Player Award Shares'):
 a=aw[y,r['player_id']]
 if r['award']=='nba mvp':a[7]=float(r['share']);a[0]=int(r['winner']=='TRUE')
 if r['award']=='nba dpoy':a[1]=int(r['winner']=='TRUE')
for y,r in rows('All-Star Selections'):aw[y,r['player_id']][4]=1
for y,r in rows('End of Season Teams'):
 if r['type'] in ('All-NBA','All-BAA','All-Defense'):aw[y,r['player_id']][2+(r['type']=='All-Defense')]=1
old=json.load(open(ROOT+'/players-200.json'))
for p in old['players']:
 for r in p['rs']:
  if r[32]:aw[r[0],p['id']][5]=1
for y,n in [(1976,'Jo Jo White'),(1977,'Bill Walton'),(2024,'Jaylen Brown')]:
 k,=[k for k,r in advanced.items() if k[0]==y and norm(r['player'])==norm(n)];aw[k][5]=1
for n,v in zip('Shai Gilgeous-Alexander|Nikola Jokic|Victor Wembanyama|Luka Doncic|Cade Cunningham|Jaylen Brown|Kawhi Leonard|Donovan Mitchell|Jalen Brunson|Kevin Durant|Jalen Duren|Chet Holmgren|Jalen Johnson|Tyrese Maxey|Jamal Murray'.split('|'),[939,634,569,250,117,89,1,1]+[0]*7):
 k,=[k for k,r in advanced.items() if k[0]==2026 and norm(r['player'])==norm(n)]
 a=aw[k];a[2]=1;a[7]=v/1000;a[0]=int(v==939)
for n in 'Rudy Gobert|Chet Holmgren|Ausar Thompson|Victor Wembanyama|Derrick White|Bam Adebayo|OG Anunoby|Scottie Barnes|Dyson Daniels|Cason Wallace'.split('|'):
 k,=[k for k,r in advanced.items() if k[0]==2026 and norm(r['player'])==norm(n)];aw[k][3]=1;aw[k][1]=int(n=='Victor Wembanyama')
champs='PHW BLB MNL MNL ROC MNL MNL MNL SYR PHW BOS STL BOS BOS BOS BOS BOS BOS BOS BOS PHI BOS BOS NYK MIL LAL NYK BOS GSW BOS POR WSB SEA LAL BOS LAL PHI BOS LAL BOS LAL LAL DET DET CHI CHI CHI HOU HOU CHI CHI CHI SAS LAL LAL LAL SAS DET SAS MIA SAS BOS LAL LAL DAL MIA MIA SAS GSW CLE GSW GSW TOR LAL MIL GSW DEN BOS OKC NYK'.split()
assert len(champs)==80
teams=c.defaultdict(set)
for y,r in rows('Advanced'):teams[y,r['player_id']].add(r['team'])
byname=c.defaultdict(list)
for k,r in advanced.items():byname[k[0],norm(r['player'])].append(k)
po={};miss=[]
def lookup(y,n,t):
 a=byname[y,norm(n)]
 if len(a)==1:return a[0]
 b=[k for k in a if t in teams[k]]
 if len(b)==1:return b[0]
for f in sorted(glob.glob('seasons_*.json')):
 for x in json.load(open(f)):
  if x['type']!='PO':continue
  y=x['year']+1;k=lookup(y,x['name'],x['team'])
  if not k:miss.append((x['name'],y,x.get('ws') or 0));continue
  g=x.get('gp')
  po[k]=[g,round(g*x['min']) if g and x.get('min')!=None else None,x.get('ws'),x.get('bpm') if y>=1974 else None,x.get('vorp') if y>=1974 else None,round(g*x['pts']) if g and x.get('pts')!=None else None,x.get('tsp')]
  aw[k][6]=int(champs[y-1947] in teams[k] and (x['team']==champs[y-1947] or len(teams[k])==1))
for y,x in rows('nba_players'):
 if y!=2026 or x['season_type']!='Playoffs':continue
 k=lookup(y,x['player'],x['team'])
 if k:
  g=int(x['gp']);z=po.setdefault(k,[None]*7);z[:2]=[g,round(g*float(x['min']))];z[5:]=[round(g*float(x['pts'])),num(x['ts_pct'])];aw[k][6]=int(x['team']=='NYK')
print('missing',len(miss),sorted(miss,key=lambda x:-x[2])[:18])
players={}
for k,r in sorted(advanced.items()):
 y,i=k;t=totals[k]
 p=players.setdefault(i,dict(id=i,rs=[]));p.update(name=r['player'],pos=r['pos'].split('-')[0])
 p['rs'].append([y]+vals(r,'age g mp ws ws_48 bpm vorp per ts_percent')+[ts(y),num(r['dws'])]+vals(t,'pts trb ast stl blk fga fta')+[max(int(v['g']) for v in league[y] if v['g']!='NA')]+po.get(k,[None]*7)+aw[k]+vals(r,'obpm dbpm'))
pool=[p for p in players.values() if len(p['rs'])>=3 and sum(r[3] or 0 for r in p['rs'])>=4000]
print(len(pool),[p['name'] for p in old['players'] if p['id'] not in {a['id'] for a in pool}])
for j in range(27,34):print(j,sum(r[j] for p in pool for r in p['rs']),[y for y in range(1947,2027) if not any(v[j-27] for k,v in aw.items() if k[0]==y)][-6:])
print([(p['name'],sum(r[33] for r in p['rs']),sum(r[20] or 0 for r in p['rs'])) for p in pool if p['name'] in ['Bill Russell','Michael Jordan','Jaylen Brown','LeBron James','Klay Thompson','Stephen Curry','Larry Bird','Kobe Bryant','Magic Johnson','Tim Duncan']])
old.update(players=pool,columns=old['columns']+['mvpShare','obpm','dbpm'])
json.dump(old,open(ROOT+'/players.json','w'),ensure_ascii=False,separators=(',',':'),allow_nan=False)
