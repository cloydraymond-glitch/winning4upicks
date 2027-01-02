import json,datetime as dt,os,urllib.request as http,urllib.parse as parse,re,hashlib,html
from pathlib import Path
leagues={'nfl':{'americanfootball_nfl':'NFL'},'nba':{'basketball_nba':'NBA','basketball_wnba':'WNBA'},'nhl':{'icehockey_nhl':'NHL'},'mlb':{'baseball_mlb':'MLB'},'ncaaf':{'americanfootball_ncaaf':'NCAAF'},'ncaab':{'basketball_ncaab':'NCAAB','basketball_wncaab':'WNCAAB'},'soccer':dict(zip(['soccer_'+k for k in 'epl spain_la_liga italy_serie_a germany_bundesliga france_ligue_one uefa_champs_league'.split()],['Premier League','La Liga','Serie A','Bundesliga','Ligue 1','Champions League'])),'tennis':{}}
for t,events in [('atp','canadian_open china_open cincinnati_open japan_open shanghai_masters swiss_indoors us_open vienna_open washington_open'),('wta','canadian_open china_open cincinnati_open guadalajara_open monterrey_open ningbo_open pan_pacific_open singapore_open us_open washington_open wuhan_open')]:
 for e in events.split(): leagues['tennis']['tennis_'+t+'_'+e]=t.upper()
pat=r'<script id="history-data" type="application/json">(.*?)</script>'
def load(page):
 return json.loads(re.search(pat,Path(page+'.html').read_text()).group(1))
def summary(data,es):
 groups={}
 for date,label,a,b,m,total in sorted(data.get('games',{}).values(),reverse=True):
  groups.setdefault(label,[]).append((date[:10],a,b,m))
 items=[]
 for label,rows in groups.items():
  date=rows[0][0]
  leaders={}
  for _,a,b,m in rows[:50]:
   for name,d in [(a,m),(b,-m)]:
    if len(leaders.setdefault(name,[]))<5:leaders[name].append(d)
  names=sorted(leaders,key=lambda n:(-len(leaders[n]),n))[:6]
  records=[f'{html.escape(n)} {sum(d>0 for d in leaders[n])}–{sum(d<0 for d in leaders[n])}–{leaders[n].count(0)}' for n in names]
  items.append(f'<p><b>{html.escape(label)} · {date} UTC</b><br>'+ ' · '.join(records)+'</p>')
 if not items:return ''
 title='Forma reciente' if es else 'Recent form'
 note='Victorias, derrotas y empates. Hasta cinco partidos por participante entre los últimos 50 de cada competición. Fecha del último encuentro recopilado.' if es else 'Wins, losses and ties for up to six participants with the largest samples. Each record uses up to five appearances in the latest 50 archived games per competition. Dates mark the latest archived game.'
 return f'<details><summary>{title}</summary><p>{note}</p>'+''.join(items)+'</details>'

def write(page,data):
 for name in [page]+{'soccer':['futbol-xg'],'tennis':['tenis-superficies']}.get(page,[]):
  f=Path(name+'.html')
  body=json.dumps(data,separators=(',',':')).replace('<',r'\u003c')
  report=summary(data,name!=page)
  text=re.sub(r"<!--form-start-->.*?<!--form-end-->",lambda m:"<!--form-start-->"+report+"<!--form-end-->",f.read_text(),flags=re.S)
  f.write_text(re.sub(pat,lambda m:m[0].split('>',1)[0]+'>'+body+'</script>',text))
def merge(d,key,label,games,now):
 # Keep scheduled events separate from the results used by the calculator.
 future=d.setdefault('fixtures',{})
 future[key]=[[g['commence_time'][:16],label,g['home_team'],g['away_team']]
              for g in games if not g.get('completed') and g.get('home_team')
              and g.get('away_team') and g.get('commence_time','')[:16]>now.strftime('%Y-%m-%dT%H:%M')]
 rows=d.setdefault('games',{})
 for g in games:
  if not g.get('completed') or not g.get('scores'):continue
  a,b=g['home_team'],g['away_team']
  scores={s['name']:s['score'] for s in g['scores']}
  if not all(str(scores.get(n)).isdigit() for n in [a,b]):continue
  x,y=int(scores[a]),int(scores[b])
  if label in ('ATP','WTA') and x==y:continue
  uid=hashlib.sha256(g['id'].encode()).hexdigest()[:20]
  if label in ('ATP','WTA'):d.setdefault('tournaments',{})[uid]=key
  rows[uid]=[g['commence_time'][:16],label,a,b,x-y,x+y]
 d['games']={i:v for i,v in rows.items() if v[0][:10]>=(now.date()-dt.timedelta(days=730)).isoformat()}
 if 'tournaments' in d:d['tournaments']={i:v for i,v in d['tournaments'].items() if i in d['games']}
 d.setdefault('checks',{})[key]=now.isoformat(timespec='minutes')
def run():
 secret=os.getenv('ODDS_API_KEY')
 if not secret:raise SystemExit('Set the ODDS_API_KEY repository secret.')
 import board, calendar
 state=board.read()
 today=dt.datetime.now(dt.timezone.utc).date()
 if state.get('day')==str(today):
  print('Daily refresh already recorded')
  return
 remaining=500
 def get(route,**args):
  nonlocal remaining
  with http.urlopen('https://api.the-odds-api.com/v4/sports/'+route+'?'+parse.urlencode(dict(apiKey=secret,**args)),timeout=18) as r:
   remaining=int(r.headers['x-requests-remaining'])
   return json.load(r)
 try: active={s['key'] for s in get('') if s.get('active')}
 except Exception: raise SystemExit('Cannot retrieve leagues. Check your API key and service status.') from None
 now=dt.datetime.now(dt.timezone.utc)
 store={p:load(p) for p in leagues}
 tasks=sorted((store[p].get('checks',{}).get(k,''),p,k,v) for p,m in leagues.items() for k,v in m.items() if k in active)
 errors=[]
 floor=14*(calendar.monthrange(today.year,today.month)[1]-today.day)
 # Count even failed attempts against this run.
 for last,p,k,v in tasks[:4]:
  if remaining<floor+2:break
  if last and last[:10]==now.date().isoformat():continue
  try:
   games=get(k+'/scores/',daysFrom=3)
   merge(store[p],k,v,games,now)
   write(p,store[p])
   print(k,'updated')
  except Exception:errors.append(k)
 board.collect(state,store,tasks,now,get,lambda:remaining-floor,errors)
 if errors:raise SystemExit('Check provider coverage for '+', '.join(errors))
if __name__=='__main__':
 import editions,build_pages
 editions.capture(build_pages)
 run()
 build_pages.now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M')
 editions.capture(build_pages)
