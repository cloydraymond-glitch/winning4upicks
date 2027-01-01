"""Keep one consistent reference book and match by provider event ID, participants and start."""
from html import escape
from collections import defaultdict
import datetime as dt,hashlib,math
from itertools import takewhile

def capture(state,now):
    archive=state.setdefault('reference',{})
    cutoff=(now.date()-dt.timedelta(days=730)).isoformat()
    for key in list(archive):
        if archive[key]['start'][:10]<cutoff:del archive[key]
    for uid,event in state.get('events',{}).items():
        start=event['start']
        if start[:10]<cutoff or event['seen']>=start or event['sport']=='tennis':continue
        key=hashlib.sha256(uid.encode()).hexdigest()[:20]
        entry={k:event[k] for k in ['start','title','sport','key']}
        old=archive.get(key,{})
        if all(old.get(k)==v for k,v in entry.items()):entry=old
        for market,side,book,hist in event['rows']:
            if book!='DraftKings' or market not in ('spreads','totals'):continue
            if market=='totals' and side!='Over':continue
            if market=='spreads' and not event['title'].endswith(' vs '+side):continue
            for point,_,stamp in hist:
                if not isinstance(point,(int,float)) or not math.isfinite(point) or point*2!=int(point*2):continue
                if stamp>=start or stamp>event['seen']:continue
                if market not in entry or stamp>=entry[market][1]:
                    entry[market]=[point,stamp]
        if 'spreads' in entry or 'totals' in entry: archive[key]=entry

def matched(raw,archive,k,leagues):
    result={}
    for uid,row in raw.items():
        stamp,label,a,b,margin,total=row
        e=archive.get(uid)
        if not e or e['sport']!=k or leagues.get(e['key'])!=label:continue
        if stamp!=e['start'] or e['title']!=b+' vs '+a:continue
        result[id(row)]=e
    return result

def sign(x):return (x>0)-(x<0)
def streak(games):
    last=sign(games[-1][1])
    return last,sum(1 for _ in takewhile(lambda g:sign(g[1])==last,reversed(games)))
def line(g,market):
    item=g[6].get(market)
    if not item:return None
    p,stamp=item
    if market=='spreads':
        if not g[2]:p=-p
        diff=g[1]+p
    else:diff=g[4]*2-g[1]-p
    return p,stamp,sign(diff)
def counts(values):
    return '–'.join(str(values.count(v)) for v in (1,-1,0)) if values else '—'
def grades(games):
    return [counts([r[2] for g in games if (r:=line(g,m))]) for m in ('spreads','totals')]

def panel(games,ten,t,table,metrics,cols,record,es):
    def fmt(v):return f'{v:g}'.replace('.',t('.',','))
    def score(g):
        return t('Win','Victoria') if g[1]>0 else t('Loss','Derrota') if g[1]<0 else t('Tie','Empate')
    def grade(g,m):
        r=line(g,m)
        if not r:return '—'
        point,stamp,outcome=r
        symbol=(t('Cover','Cubre') if outcome>0 else t('Miss','No cubre')) if m=='spreads' else (t('Over','Más') if outcome>0 else t('Under','Menos'))
        if not outcome:symbol=t('Push','Empate')
        return ('+' if point>0 and m=='spreads' else '')+fmt(point)+' · '+symbol+' · '+stamp.replace('T',' ')
    result,n=streak(games)
    label={1:t('wins','victorias'),-1:t('losses','derrotas'),0:t('ties','empates')}[result]
    text='<h3>'+t('Recorded streak','Racha registrada')+' · '+label+' × '+str(n)+'</h3>'
    groups=[(t('Last ','Últimos ')+str(size),games[-size:]) for size in (5,10,20)]
    groups.append((t('All recorded','Todo el archivo'),games))
    extra=[] if ten else ['ATS',t('O/U/P','Más/Menos/E')]
    text+=table([t('Window','Tramo'),'N']+cols(ten)+extra,[[name,len(rows)]+metrics(rows,ten)+([] if ten else grades(rows)) for name,rows in groups])
    opponents=defaultdict(list)
    for g in games:opponents[g[5]].append(g)
    text+='<details><summary>'+t('Head-to-head','Duelos directos')+' · '+str(len(opponents))+'</summary>'
    text+=table([t('Opponent','Rival'),'N',t('Latest UTC','Último UTC')]+cols(ten)+extra,[[name,len(rows),rows[-1][0][:10]]+metrics(rows,ten)+([] if ten else grades(rows)) for name,rows in sorted(opponents.items(),key=lambda v:v[1][-1][0],reverse=True)])+'</details>'
    text+='<details><summary>'+t('Last 20 results','Últimos 20 resultados')+'</summary>'
    titles=['UTC',t('Opponent','Rival'),t('Result','Resultado')]
    if not ten:titles+=[t('Venue','Sede'),t('Score','Marcador'),t('Spread · UTC','Hándicap · UTC'),t('Total · UTC','Total · UTC')]
    rows=[]
    for g in reversed(games[-20:]):
        row=[g[0].replace('T',' '),g[5],score(g)]
        if not ten:row+=[t('Home','Local') if g[2] else t('Away','Visitante'),fmt(g[4])+'–'+fmt(g[4]-g[1]),grade(g,'spreads'),grade(g,'totals')]
        rows.append(row)
    return text+table(titles,rows)+'</details><h3>'+t('Historical splits','Desglose histórico')+'</h3>'

def guide(t,ten):
    text=t('N counts saved finals. Each window uses up to 5, 10 or 20 recorded starts, newest first. Streaks describe consecutive results in this archive. Missing games can change a streak.','N cuenta resultados guardados. Cada tramo incluye hasta 5, 10 o 20 partidos registrados, del más reciente al más antiguo. Las rachas pueden cambiar si faltan encuentros.')
    if ten:return text+t(' Tennis uses match results only.',' Para tenis solo se usan resultados de partidos.')
    return text+t(' ATS shows covers, misses and pushes. O/U/P shows overs, unders and pushes. Only matched DraftKings pregame snapshots count, using the last observed whole or half line and the reported final score. These are comparisons, not confirmed closing lines or official settlements. A dash means no comparable observation.',' ATS indica hándicaps cubiertos, fallados y empatados. Más/Menos/E indica totales superiores, inferiores e iguales a la línea. Se compara el marcador final con la última línea entera o de medio punto observada antes del inicio en DraftKings. Son comparaciones, no cierres confirmados ni liquidaciones oficiales. Una raya indica que falta una observación comparable.')
