"""Bilingual static profiles from archived results and scheduled starts."""
from collections import defaultdict
from datetime import date
from html import escape as h
from pathlib import Path
from urllib.parse import urlencode
import json, trends, power_rankings as power, board, seasons

CSS="""
nav{flex-wrap:wrap}
#tc{max-width:1080px;margin:auto;padding:32px 5% 64px;overflow-wrap:anywhere}
#tc h1{font-size:clamp(32px,5vw,62px);letter-spacing:-.04em;line-height:1.06;margin:20px 0}
#tc h2{font-size:23px;margin:32px 0 12px}
#tc a,#tc summary{color:var(--lime,#cfff52);cursor:pointer}
#tc .row,#tc .bar{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;padding:14px 0;border-bottom:1px solid #ffffff24;align-items:center}
#tc .bar{font-size:14px;font-weight:700}
#tc .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:12px;margin:16px 0}
#tc article,#tc details,#tc input{background:#142233;color:#fff;border:1px solid #334558;border-radius:14px;padding:16px;min-width:0}
#tc details{margin:10px 0}#tc input{width:100%;box-sizing:border-box;font-size:17px}
#tc strong{display:block;font-size:24px;margin:6px 0;font-variant-numeric:tabular-nums}
#tc small,#tc p{color:#c2d0df;line-height:1.6}
#tc [hidden]{display:none}
"""
SEARCH="""<script>
const q=document.querySelector('#lookup'), clean=v=>v.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
q.oninput=()=>{let n=0;const v=clean(q.value.trim());
document.querySelectorAll('#tc details').forEach(d=>{let count=0;
d.querySelectorAll('article').forEach(a=>{a.hidden=!clean(a.textContent).includes(v);if(!a.hidden)count++});
d.open=!!v&&!!count;d.hidden=!!v&&!count;n+=count});
document.querySelector('#empty').hidden=n>0||!v};
</script>"""

def render(s):
    prices={}
    for event in board.read().get('events',{}).values():
        for market,name,book,values in event['rows']:
            if market=='h2h' and book=='DraftKings' and values:
                _,price,stamp=values[-1]
                prices[event['label'],event['start'],event['title'],name]=(price,stamp)
    for es in (False,True):
        def t(a,b):return b if es else a
        lang=t('en','es')
        home=['/teams.html','/equipos.html']
        title=t('Team & player research','Análisis de equipos y jugadores')
        def paths(l,a):return [s.team(l,a),s.path('perfiles',l,a)]
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        top=s.absolute(src[src.index('<body>'):src.index('<main>')])
        if not es:top=s.nav(top)
        foot=s.absolute(src[src.index('<footer>'):])
        def save(paths_,heading,desc,body,entity,index=True):
            url=s.base+paths_[es]
            if index:s.urls.add(url)
            alt=''.join(f'<link rel="alternate" hreflang="{code}" href="{s.base+paths_[j]}">' for code,j in [('en',0),('es',1),('x-default',0)])
            meta='' if index else '<meta name="robots" content="noindex,follow">'
            schema={'@context':'https://schema.org','@type':'CollectionPage' if paths_==home else 'WebPage','url':url,'name':heading,'description':desc,'inLanguage':lang,'mainEntity':entity,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':s.base+'/'}}
            data=json.dumps(schema).replace('<',r'\u003c')
            file=s.out/paths_[es][1:]
            file.parent.mkdir(exist_ok=True)
            file.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(heading)} | Winning4U Picks</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{url}">{alt}{meta}
<meta property="og:title" content="{h(heading)}"><meta property="og:url" content="{url}"><meta property="og:description" content="{h(desc)}">
<link rel="stylesheet" href="/assets/site.css"><style>{s.consent}{CSS}</style><script type="application/ld+json">{data}</script><script defer src="/analytics.js"></script></head>
{top}<main id="tc"><div class="bar">{s.link(home[es],title)}{s.link(paths_[not es],t('Español','English'))}</div>
<h1>{h(heading)}</h1><p>{h(desc)}</p>{body}
<p>{t('Source: The Odds API. Coverage rotates and may be incomplete. All times are scheduled starts in UTC. Records show wins, losses and draws in that order.','Fuente: The Odds API. La cobertura rota y puede ser parcial. Los horarios de inicio se indican en UTC. El balance muestra victorias, derrotas y empates en ese orden.')}</p>
<small>{t('Built','Generado')} · {s.now.replace('T',' ')} UTC</small></main>{foot}''')
        def card(label,value,n):
            return f'<article>{h(label)}<strong>{h(value)}</strong><small>{n} '+t('results','resultados')+'</small></article>'
        def row(left,right):return f'<div class="row"><span>{left}</span><b>{right}</b></div>'
        groups=[];items=[]
        for k,sport in s.sports.items():
            if es:sport=dict(ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario',soccer='Fútbol',tennis='Tenis').get(k,sport)
            ten=k=='tennis'
            raw=s.load(k)
            finals=defaultdict(list);future=defaultdict(set)
            for g in raw.get('games',{}).values():finals[g[1]].append(g)
            for events in raw.get('fixtures',{}).values():
                for stamp,l,a,b in events:
                    if stamp>s.now and a and b and a!=b:
                        future[l,a].add((stamp,b,True));future[l,b].add((stamp,a,False))
            cards=[]
            for l in sorted(set(finals)|{key[0] for key in future}):
                teams=trends.collect(finals[l])
                rated=power.groups(finals[l],date.fromisoformat(s.now[:10]),ten)[0]
                ranks=power.ranks(rated,'power')
                for a in sorted(set(teams)|{name for league,name in future if league==l}):
                    games=teams.get(a,[])
                    upcoming=sorted(future[l,a])
                    dest=paths(l,a)
                    label=f'{a} · {l}'
                    rec=trends.record(games)
                    n=len(games)
                    cards.append(f'<article>{h(l)} · {rec}<br>{s.link(dest[es],a)}</article>')
                    if n>=2:items.append(s.base+dest[es])
                    heading=label+t(' results & schedule',' · resultados y calendario')
                    desc=t(f'{a} has a {rec} record across {n} archived results in {l}.',f'El balance de {a} en {l} es de {rec} en {n} resultados registrados.') if games else t('Awaiting the first final in our archive.','Aún no hay resultados en el archivo.')
                    if upcoming:
                        stamp,b,_=upcoming[0]
                        desc+=t(f' Next listed opponent: {b} ({stamp[:10]} UTC).',f' Próximo rival registrado: {b} ({stamp[:10]} UTC).')
                    body='<div class="tiles">'
                    if games:
                        season=trends.season(l,games[-1][0])
                        sample=[g for g in games if trends.season(l,g[0])==season]
                        body+=card(t('Season sample','Muestra de temporada')+' · '+season,trends.record(sample),len(sample))
                        body+=card(t('Recent form','Forma reciente'),trends.record(games[-5:]),min(n,5))
                        if not ten:
                            for side in (True,False):
                                subset=[g for g in sample if g[2]==side]
                                if subset:body+=card(t('Listed home','Local designado') if side else t('Listed away','Visitante designado'),trends.record(subset),len(subset))
                            avg=lambda j:format(sum(g[4]-j*g[1] for g in sample)/len(sample),'.2f').replace('.',t('.',','))
                            body+=card(t('Avg. for / against','Media a favor / en contra'),avg(0)+' / '+avg(1),len(sample))
                        if len(rated)>1 and a in ranks:body+=card(t('Power rank · 90 days','Clasificación · 90 días'),f'#{ranks[a]} / {len(rated)}',rated[a]['games'])
                    body+='</div>'
                    if games:body+='<small>'+t('Season samples use July–June except MLB, WNBA and tennis (calendar year). Venue designations can include neutral sites.','Las muestras abarcan julio–junio salvo MLB, WNBA y tenis (año natural). Las designaciones pueden incluir sedes neutrales.')+'</small>'
                    body+='<h2>'+t('Upcoming matchups','Próximos encuentros')+'</h2>'
                    if not upcoming:body+='<p>'+t('No upcoming start in this snapshot.','Sin próximos partidos en esta actualización.')+'</p>'
                    for stamp,b,side in upcoming[:10]:
                        prior=[g for g in games if g[5]==b]
                        text=t('Previous meetings','Duelos anteriores')+f' ({len(prior)}) · '+trends.record(prior)
                        key=(l,stamp,(b+' vs '+a if side else a+' vs '+b),a)
                        if key in prices:
                            price,seen=prices[key]
                            text+=f'<br>DraftKings · {h(a)} '+t('win','victoria')+f' · {price} ({seen.replace("T"," ")} UTC)'
                        body+=row(stamp.replace('T',' ')+' UTC<br>'+s.link(paths(l,b)[es],b),text)
                    if games:
                        body+='<h2>'+t('Latest results','Últimos resultados')+'</h2>'
                        for stamp,d,side,_,own,b,_ in reversed(games[-10:]):
                            result=t('Win','Victoria') if d>0 else t('Loss','Derrota') if d<0 else t('Draw','Empate')
                            if not ten:result+=f' · {own:g}–{own-d:g}'
                            body+=row(stamp[:10]+' · '+s.link(paths(l,b)[es],b),result)
                        body+='<h2>'+t('Head-to-head archive','Historial por rival')+'</h2>'
                        opponents=defaultdict(list)
                        for g in games:opponents[g[5]].append(g)
                        for b,history in sorted(opponents.items()):
                            query=urlencode(dict(sport=k,league=l,a=a,b=b,n=5))
                            body+=row(s.link(t('/analyzer.html#','/comparador.html#')+h(query),b+' ↗'),trends.record(history))
                    body+='<div class="bar">'+s.link(seasons.path(es,k),sport)+s.link(trends.route(k,es),t('Statistics','Estadísticas'))+s.link(power.route(k,es),t('Power rankings','Clasificación'))+s.link(t('/odds.html','/cuotas.html'),t('Odds','Cuotas'))+'</div>'
                    entity={'@type':'Person' if ten else 'SportsTeam','name':a}
                    if not ten:entity['sport']=sport
                    save(dest,heading,desc,body,entity,n>=2)
            empty=t('Waiting for coverage.','En espera de datos.') if not cards else ''
            groups.append(f'<details id="{k}"><summary>{h(sport)} · {len(cards)}</summary><div class="tiles">'+''.join(cards)+empty+'</div></details>')
        prompt=t('Search by team, player or league','Buscar por equipo, jugador o liga')
        body=f'<input type="search" id="lookup" aria-label="{prompt}" placeholder="{prompt}"><p hidden id="empty">{t("No matches","Sin coincidencias")}</p>'+''.join(groups)+SEARCH
        save(home,title,t('Find recent results, season splits, opponents and scheduled games across eight sports categories.','Consulta resultados, estadísticas de temporada, rivales y próximos partidos en ocho categorías deportivas.'),body,{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':j,'url':url} for j,url in enumerate(items,1)]})
