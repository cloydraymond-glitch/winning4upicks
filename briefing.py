"""A rolling bilingual edition. Uses only snapshots already saved in the repository."""
from collections import defaultdict
from datetime import datetime,timedelta
from html import escape as h
from pathlib import Path
from statistics import mean
from urllib.parse import urlencode
import json
import board,history,trends

def shift(stamp,hours):
    return (datetime.fromisoformat(stamp[:16])+timedelta(hours=hours)).isoformat(timespec='minutes')

def changes(events,sport,now):
    # Same event, book, side, market and point only. Skip early quotes on changed lines.
    found=[]
    for event in events.values():
        if event['sport']!=sport or not now<event['start']<=shift(now,48):continue
        for market,side,book,ticks in event['rows']:
            if market!='h2h':continue
            valid=sorted((ts,price) for point,price,ts in ticks if point is None and shift(now,-72)<=ts<=now and ts<event['start'])
            if len(valid)<2:continue
            a,x=valid[0];b,y=valid[-1]
            if a<b and abs(x-y)>=0.005:
                found.append((abs(100/x-100/y),event['title'],side,book,a,x,b,y))
    return max(found,default=None)

def render(site):
    cache=board.read()
    data={k:site.load(k) for k in site.sports}
    stamps=[v[:16] for d in data.values() for v in d.get('checks',{}).values()]
    stamps.extend(v[:16] for v in cache.get('checked',{}).values())
    now=max((s for s in stamps if s<=site.now),default=None)
    for es in (False,True):
        write(site,data,cache,now,es)

def write(site,data,cache,now,es):
    def t(a,b):return b if es else a
    def fmt(x):return f'{x:.2f}'.replace('.',t('.',','))
    def when(s):return s[:16].replace('T',' ')+' UTC'
    lang=t('en','es')
    paths=['/briefing.html','/resumen.html']
    path=paths[es];url=site.base+path
    sports=site.sports.copy()
    if es:sports.update(ncaab='Baloncesto universitario',ncaaf='Fútbol americano universitario',soccer='Fútbol',tennis='Tenis')
    title=t('Daily sports briefing','Resumen deportivo diario')
    desc=t('Read the latest recorded scores, streaks, scoring changes and upcoming matchups across eight sports categories. Includes source times and sample sizes.','Consulta marcadores, rachas, cambios de anotación y próximos duelos en ocho categorías deportivas, con horarios y tamaños de muestra.')
    src=Path(t('nba.html','futbol-xg.html')).read_text()
    header=site.absolute(src[src.index('<body>'):src.index('<main>')])
    if not es:header=site.nav(header)
    footer=site.absolute(src[src.index('<footer>'):])
    sections=[];leads=[];items=[];total=0;upcoming=0
    for k,name in sports.items():
        d=data[k];ten=k=='tennis'
        by=defaultdict(list);future=set();checks=defaultdict(list)
        for key,stamp in d.get('checks',{}).items():
            if key in site.leagues[k]:checks[site.leagues[k][key]].append(stamp[:16])
        if now:
            for r in sorted(d.get('games',{}).values()):
                if shift(now,-24*90)<=r[0]<=now:by[r[1]].append(r)
            for key,group in d.get('fixtures',{}).items():
                if d.get('checks',{}).get(key,'')[:16]<shift(now,-48):continue
                for event in group:
                    if now<event[0]<=shift(now,48) and event[2]!=event[3]:future.add(tuple(event))
        upcoming+=len(future)
        news=[]
        for league,games in by.items():
            recent=[r for r in games if r[0]>=shift(now,-72)]
            if not recent:continue
            total+=len(recent)
            last=max(r[0] for r in recent)
            start,_,home,away,m,combined=max(recent,key=lambda r:(r[0][:10],abs(r[4]),r[0]))
            win,lose=map(h,(home,away) if m>=0 else (away,home))
            score=f'{(combined+abs(m))//2}–{(combined-abs(m))//2}'
            if m==0:headline=t(f'{win} and {lose} drew {score}',f'{win} y {lose} empataron {score}')
            else:headline=t(f'{win} beat {lose}',f'{win} venció a {lose}')+('' if ten else ' '+score)
            leads.append((start,k,headline))
            body=f'<small>{h(league)} · {when(start)}</small><h3>{headline}</h3>'
            if not ten:
                count=len(recent)
                close=sum(abs(r[4])<=1 for r in recent)
                unit={'soccer':t('goals','goles'),'nhl':t('goals','goles'),'mlb':t('runs','carreras')}.get(k,t('points','puntos'))
                value=fmt(mean(r[5] for r in recent))
                if count>=2:
                    body+='<p>'+t(f'The {count} recorded games averaged {value} combined {unit}. Games decided by one or tied: {close}.',f'Los {count} partidos registrados promediaron {value} {unit} entre ambos equipos. Partidos con diferencia de uno o empate: {close}.')+'</p>'
                else:body+='<p>'+t('Only one final in this window.','Solo hay un resultado final en este período.')+'</p>'
            teams=trends.collect(games)
            runs=defaultdict(list);moves=[]
            for participant,g in teams.items():
                if g[-1][0]<shift(now,-72):continue
                direction,n=history.streak(g)
                if direction and n>=2:runs[direction].append((n,h(participant)))
                if not ten and len(g)>=6:
                    earlier=mean(r[4] for r in g[-6:-3]);latest=mean(r[4] for r in g[-3:])
                    if earlier!=latest:moves.append((abs(latest-earlier),h(participant),earlier,latest))
            for direction,label in [(1,t('Straight wins','Victorias seguidas')),(-1,t('Straight losses','Derrotas seguidas'))]:
                if runs[direction]:
                    n,who=max(runs[direction])
                    body+=f'<p><b>{label} · {n}</b> — {who}</p>'
            if moves:
                _,who,x,y=max(moves)
                body+='<p>'+t(f'{who} averaged {fmt(y)} {unit} in the last three recorded games, compared with {fmt(x)} in the previous three.',f'{who} promedió {fmt(y)} {unit} en los tres últimos partidos registrados, frente a {fmt(x)} en los tres anteriores.')+'</p>'
            news.append((last,body))
        contents=''.join('<div class="storyline">'+v+'</div>' for _,v in sorted(news,reverse=True))
        if not news:contents+='<p>'+t('No finals recorded for this 72-hour window.','Sin resultados finales registrados en estas 72 horas.')+'</p>'
        if future:
            def weight(row):
                stamp,l,a,b=row
                games=by[l]
                return -min(sum(n in g[2:4] for g in games) for n in (a,b)),stamp,l,a,b
            _,stamp,l,a,b=min(map(weight,future))
            contents+='<div class="next"><small>'+t('On the schedule','En el calendario')+' · '+h(l)+' · '+when(stamp)+'</small><h3>'+h(b)+' vs '+h(a)+'</h3>'
            histories=trends.collect(by[l])
            if all(histories[n] for n in (a,b)):
                contents+='<p>'+t('Last five or fewer, wins–losses–ties','Últimos cinco o menos, victorias–derrotas–empates')+' · '+' / '.join(h(n)+' '+trends.record(histories[n][-5:]) for n in (b,a))+'</p>'
                params=urlencode(dict(sport=k,league=l,a=b,b=a,n=5))
                contents+=site.link(t('/analyzer.html','/comparador.html')+'#'+h(params),t('Compare both sides →','Comparar rivales →'))
            contents+='</div>'
        movement=changes(cache.get('events',{}),k,now) if now else None
        if movement:
            _,match,side,book,a,x,b,y=movement
            side=t('Draw','Empate') if side=='Draw' else side
            contents+='<p><b>'+t('Observed moneyline','Cuota de ganador observada')+'</b> · '+h(match)+' · '+h(book)+' · '+h(side)+f'<br>{fmt(x)} ({when(a)}) → {fmt(y)} ({when(b)})</p>'
        check=' · '.join(h(l)+' '+when(max(ts)) for l,ts in sorted(checks.items()))
        contents+='<p class="checks">'+(t('Results checked','Resultados consultados')+' · '+check if check else t('Awaiting first results check.','Pendiente de la primera consulta.'))+'</p>'
        links=site.link(trends.route(k,es),t('Trends','Tendencias'))+' · '+site.link(t('/daily.html#','/diario.html#')+k,t('Research','Análisis'))+' · '+site.link(t('/previews.html#','/previas.html#')+k,t('Previews','Previas'))
        sections.append(f'<section id="{k}"><h2>{h(name)}</h2>{contents}<div>{links} · <a href="#digest">↑ {t("Top","Inicio")}</a></div></section>')
        items.append({'@type':'ListItem','position':len(items)+1,'name':name,'url':url+'#'+k})
    published=when(now) if now else t('Awaiting data','Sin datos')
    nav=''.join(site.link('#'+k,v) for k,v in sports.items())
    lead=''.join(f'<a href="#{k}"><small>{h(sports[k])}</small><br>{v}</a>' for _,k,v in sorted(leads,reverse=True)[:3])
    info=t(f'{total} recorded finals from starts in the previous 72 hours. {upcoming} scheduled starts in the next 48 hours as of this edition.',f'{total} resultados finales de partidos iniciados en las 72 horas anteriores. {upcoming} inicios previstos en las 48 horas siguientes al cierre del resumen.')
    method=t('This automated report uses saved results and schedules from The Odds API. Times are scheduled starts in UTC. Each competition highlights the largest margin on its latest recorded date. Streaks and scoring comparisons use up to 90 days of collected matches. The featured fixture favors opponents with more shared coverage. Rotating data can miss games. Price changes require two different observations for the same selection and book. These are snapshots, not live prices or predictions.','Este resumen automático utiliza resultados y calendarios guardados de The Odds API. Las horas indican inicios programados en UTC. Se destaca el mayor margen de la última fecha registrada por competición. Las rachas y comparaciones usan hasta 90 días de datos. Se priorizan duelos con más datos de ambos rivales. La cobertura rotativa puede omitir partidos. Los cambios de cuota requieren dos observaciones distintas de la misma selección y casa. Son capturas, no cuotas en directo ni pronósticos.')
    graph={'@context':'https://schema.org','@type':'CollectionPage','name':title,'description':desc,'inLanguage':lang,'url':url,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'},'mainEntity':{'@type':'ItemList','itemListElement':items}}
    if now:graph['dateModified']=now+':00Z'
    meta=''
    if total or upcoming:site.urls.add(url)
    else:meta='<meta name="robots" content="noindex,follow">'
    alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+paths[i]}">' for l,i in [('en',0),('es',1),('x-default',0)])
    (site.out/path[1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | Winning4U Picks</title><meta name="description" content="{desc}">{meta}<link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{CSS}</style><script type="application/ld+json">{json.dumps(graph)}</script><script defer src="/analytics.js"></script></head>
{header}<main id="digest"><div class="line"><small>{t('Edition','Edición')} · {published}</small><a id="edition" href="{paths[not es]}">{t('Español','English')} ↗</a></div><h1>{title}</h1><p>{info}</p>
<div class="jump">{nav}</div><div class="leads">{lead}</div>{''.join(sections)}
<aside><h2>{t('About this briefing','Sobre este resumen')}</h2><p>{method}</p><a href="https://the-odds-api.com/">The Odds API ↗</a></aside></main>
<script>function syncEdition(){{document.getElementById('edition').hash=location.hash}}syncEdition();addEventListener('hashchange',syncEdition)</script>{footer}''')
CSS="""
#digest{max-width:1000px;padding:30px 0;overflow-wrap:anywhere}#digest h1{font-size:clamp(44px,8vw,90px);line-height:1}
#digest h2{font-size:clamp(32px,5vw,54px)}#digest h3{font-size:clamp(24px,3.6vw,36px);margin:10px 0;line-height:1.05}
#digest .line,#digest .jump{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:20px 0}
#digest a,#digest b{color:var(--lime)}#digest a:hover{text-decoration:underline}#digest p{color:#c7d3d6;max-width:78ch}
#digest .leads{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:12px}
#digest .leads a,#digest .next{background:#172329;border-radius:12px;padding:20px;border-top:3px solid var(--lime);color:white;font-weight:bold}
#digest section,#digest aside{padding:34px 0}#digest .storyline{margin:22px 0}#digest .checks{font-size:14px}#digest .next{font-weight:normal;margin:20px 0}
"""
