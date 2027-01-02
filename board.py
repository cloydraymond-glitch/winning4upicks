"""Two rotating US price snapshots per day. No network access during site builds."""
from pathlib import Path
from html import escape as h
import json,datetime as dt,math
from collections import defaultdict

cache=Path('board-cache.html') # existing workflow stages HTML only
def read():
    return json.loads(cache.read_text()) if cache.exists() else {}

def collect(state,store,tasks,now,get,available,errors):
    import history
    history.capture(state,now)
    import movement
    movement.capture(state,now)
    checks=state.setdefault('checked',{})
    events=state.setdefault('events',{})
    stamp=now.strftime('%Y-%m-%dT%H:%M')
    stop=(now+dt.timedelta(days=5)).strftime('%Y-%m-%dT%H:%M:%SZ')
    def priority(row):
        _,p,k,label=row
        fixtures=store[p].get('fixtures',{}).get(k,[])
        return (checks.get(k,'')>=(now-dt.timedelta(days=7)).isoformat()[:16],not any(stamp<g[0]<stop[:16] for g in fixtures),checks.get(k,''),k)
    chosen=[]
    # Revisit a recent board on alternating days within the same two requests.
    if now.date().toordinal()%2==0:
        yesterday=(now.date()-dt.timedelta(days=1)).isoformat()
        counts=defaultdict(int)
        for event in events.values():
            if event['start']>stamp and event['seen'][:10]==yesterday:
                counts[event['key']]+=1
        eligible=[r for r in tasks if counts[r[2]]]
        if eligible:chosen.append(max(eligible,key=lambda r:counts[r[2]]))
    for row in sorted(tasks,key=priority):
        if row[1] not in [x[1] for x in chosen]:chosen.append(row)
    for _,p,k,label in (chosen+[x for x in sorted(tasks,key=priority) if x not in chosen])[:2]:
        if available()<3:break
        try:
            data=get(k+'/odds/',regions='us',markets='h2h,spreads,totals',oddsFormat='decimal',commenceTimeTo=stop)
            fresh={}
            for g in data:
                start=g['commence_time'][:16]
                if start<=stamp:continue
                uid=g['id']
                old=events.get(uid,{})
                rows=[]
                for b in g['bookmakers']:
                    for m in b['markets']:
                        for o in m['outcomes']:
                            price=float(o['price'])
                            if not math.isfinite(price) or price<=1:continue
                            key=[m['key'],o['name'],b['title']]
                            past=next((r[3] for r in old.get('rows',[]) if r[:3]==key),[]) if old.get('start')==start else []
                            tick=[o.get('point'),price,(m.get('last_update') or b.get('last_update') or stamp)[:16]]
                            if not past or past[-1]!=tick:past=past+[tick]
                            rows.append(key+[past[:1]+past[1:][-5:]])
                if rows:fresh[uid]=dict(key=k,sport=p,label=g.get('sport_title') or label,start=start,
                    title=g['away_team']+' vs '+g['home_team'],rows=rows,seen=stamp)
            for uid in list(events):
                if events[uid]['key']==k:del events[uid]
            events.update(fresh)
            checks[k]=stamp
            print(k,len(fresh),'odds events')
        except Exception:errors.append(k+' odds')
    state['events']={i:v for i,v in events.items() if v['start']>stamp}
    history.capture(state,now)
    movement.capture(state,now)
    state['day']=stamp[:10]
    cache.write_text(json.dumps(state,ensure_ascii=True).replace('<',r'\u003c'))

def prices(d):
    us=round(100*(d-1)) if d>=2 else -round(100/(d-1))
    from fractions import Fraction
    return f'<b data-us="{us:+}" data-fr="{Fraction(d-1).limit_denominator(100)}">{d:.3f}</b>'

def render(site,es):
    def t(a,b):return b if es else a
    path=t('/odds.html','/cuotas.html')
    url=site.base+path
    lang=t('en','es')
    names=site.sports.copy()
    if es:names.update(soccer='Fútbol',tennis='Tenis',ncaab='Baloncesto universitario',ncaaf='Fútbol americano universitario')
    state=read()
    cutoff=(dt.datetime.fromisoformat(site.now)-dt.timedelta(hours=48)).isoformat(timespec='minutes')
    games=sorted([v for v in state.get('events',{}).values() if v['start']>site.now and v['seen']>=cutoff],key=lambda v:v['start'])
    title=t('Sports betting odds comparison','Comparador de cuotas deportivas')
    desc=t('Compare US sportsbook moneylines, spreads and totals in decimal, American or fractional odds. Check timestamps and changes since the first observation.','Compara cuotas de ganador, hándicap y totales de casas de EE. UU. Consulta horarios y cambios en formato decimal, americano o fraccionario.')
    src=Path(t('nba.html','futbol-xg.html')).read_text()
    header=site.absolute(src[src.index('<body>'):src.index('<main>')])
    if not es:header=site.nav(header)
    foot=site.absolute(src[src.index('<footer>'):])
    body=f'<p class="tag">US · THE ODDS API &nbsp; / &nbsp; UTC &nbsp; · &nbsp; <a href="{t("/cuotas.html","/odds.html")}">{t("Español","English")}</a></p><h1>{title}</h1>'
    body+='<p>'+t('Daily rotation across leagues. Prices are snapshots, not live quotes. All dates and times are UTC.','Rotación diaria entre ligas. Las cuotas son capturas, no precios en vivo. Fechas y horas en UTC.')+'</p>'
    body+='<div class="bar"><label>'+t('Display','Formato')+' <select id="fmt"><option value="dec">Decimal</option><option value="us">'+t('American','Americano')+'</option><option value="fr">'+t('Fractional','Fraccionario')+'</option></select></label><a href="'+t('/previews.html','/previas.html')+'">'+t('Game previews','Previas')+' →</a></div>'
    body+='<div class="bar">'+''.join(f'<a href="#{k}">{name} · {sum(g["sport"]==k for g in games)}</a>' for k,name in names.items())+'</div>'
    body+='<p>'+t('Green marks the highest decimal return across two or more books for the same market, side and line. Times may differ. Expand a book for observed changes. The first price we saw may differ from the opener.','El verde indica el mayor retorno decimal entre dos o más casas para el mismo mercado, selección y línea. Los horarios pueden variar. Abre cada casa para consultar cambios. La primera cuota observada puede diferir de la inicial.')+'</p>'
    items=[]
    for k,name in names.items():
        group=[g for g in games if g['sport']==k]
        body+=f'<section id="{k}"><h2>{name}</h2>'
        if not group:body+='<p>'+t('No recent upcoming prices in this rotation.','Sin cuotas recientes para próximos eventos en esta rotación.')+'</p>'
        for g in group:
            anchor='game-'+str(len(items)+1)
            items.append({'@type':'ListItem','position':len(items)+1,'name':g['title'],'url':url+'#'+anchor})
            body+=f'<article id="{anchor}" data-start="{g["start"]}Z"><small>{h(g["label"])} · {g["start"].replace("T"," ")} UTC</small><h3>{h(g["title"])}</h3>'
            markets=defaultdict(list)
            for m,side,book,hist in g['rows']:
                markets[m,side,hist[-1][0]].append((hist[-1][1],book,hist))
            for (m,side,line),rows in sorted(markets.items(),key=lambda r:str(r[0])):
                label={'h2h':t('Moneyline','Ganador'),'spreads':t('Spread','Hándicap'),'totals':t('Total','Total')}[m]
                side={'Draw':'Empate','Over':'Más','Under':'Menos'}.get(side,side) if es else side
                point='' if line is None else (f'{line:+g}' if m=='spreads' else str(line))
                body+=f'<h4>{label} · {h(side)} {point}</h4>'
                for d,book,hist in sorted(rows,reverse=True):
                    best=len(rows)>1 and d==max(x[0] for x in rows)
                    body+=f'<details><summary>{h(book)} <strong class="{"best" if best else ""}">{prices(d)}</strong> <small>{hist[-1][2].replace("T"," ")} UTC</small></summary>'
                    for pt,pr,ts in hist:body+=f'<div>{ts.replace("T"," ")} UTC · {pt if pt is not None else ""} {prices(pr)}</div>'
                    body+='</details>'
            body+='</article>'
        body+='</section>'
    body+='<p>'+t('Decimal includes the stake. American odds use a 100-unit basis. Fractional odds show profit relative to stake. Conversions are rounded. History retains the first and up to five later observations per selection and book.','La cuota decimal incluye la apuesta. El formato americano usa una base de 100 unidades. Las fracciones indican ganancia sobre apuesta. Conversiones redondeadas. Se conserva la primera observación y hasta cinco posteriores por selección y casa.')+' · <a href="https://the-odds-api.com/">The Odds API</a></p>'
    schema=json.dumps({'@context':'https://schema.org','@type':'CollectionPage','name':title,'url':url,'inLanguage':lang,'mainEntity':{'@type':'ItemList','itemListElement':items}}).replace('<',r'\u003c')
    eligible=any(len({r[2] for r in g['rows']})>=2 for g in games)
    if eligible:site.urls.add(url)
    robots='' if eligible else '<meta name="robots" content="noindex,follow">'
    alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base}/{p}.html">' for l,p in [('en','odds'),('es','cuotas'),('x-default','odds')])
    (site.out/path[1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | Winning4U Picks</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}">{alt}{robots}<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}
nav,.bar{{display:flex;flex-wrap:wrap;gap:14px}} .bar{{margin:22px 0;align-items:center}} .bar a,select{{background:#202a30;color:white;padding:9px 14px;border:1px solid #44535a;border-radius:8px}}article{{padding:clamp(12px,3vw,32px);background:#141e23;border-radius:18px;margin:16px 0}}summary{{cursor:pointer;padding:9px 0;border-top:1px solid #364349}}summary strong{{margin:0 16px}}small{{color:#b8c6cc}}.best,.tag,h4{{color:#c1ff39}}h3{{font-size:1.5rem}}main{{overflow-wrap:anywhere}}</style><script type="application/ld+json">{schema}</script><script defer src="/analytics.js"></script></head>{header}<main>{body}</main>
<script>
const fmt=document.getElementById('fmt');
document.querySelectorAll('[data-us]').forEach(b=>b.dataset.dec=b.textContent);
fmt.onchange=()=>document.querySelectorAll('[data-us]').forEach(b=>b.textContent=b.dataset[fmt.value]);
function expire(){{document.querySelectorAll('[data-start]').forEach(a=>a.hidden=Date.parse(a.dataset.start)<=Date.now())}}
expire();setInterval(expire,60000)
</script>{foot}''')
