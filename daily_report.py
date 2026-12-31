"""Static bilingual daily research. The build reads the same finals and fixture cache as the archive."""
import datetime as dt
import json
from html import escape as esc
from collections import defaultdict
from pathlib import Path
from statistics import mean
from itertools import takewhile
from fractions import Fraction

def render(site,es):
    def t(en,spanish):return spanish if es else en
    def fmt(x):return f'{float(x):.2f}'.replace('.',t('.',','))
    lang=t('en','es')
    paths={'en':'/daily.html','es':'/diario.html'}
    path=paths[lang]
    url=site.base+path
    sports=site.sports.copy()
    if es:sports.update(ncaab='Baloncesto universitario',ncaaf='Fútbol americano universitario',soccer='Fútbol',tennis='Tenis')
    day=dt.date.fromisoformat(site.now[:10])
    ago=lambda n:(day-dt.timedelta(days=n)).isoformat()
    def stamp(when):return when[:16].replace('T',' ')+' UTC'
    def check_text(checks):
        if not checks:return t('Awaiting coverage','Sin datos aún')
        return t('Last check','Última consulta')+' · '+stamp(max(checks))
    def unit(k):
        return {'soccer':t('goals','goles'),'nhl':t('goals','goles'),'mlb':t('runs','carreras')}.get(k,t('points','puntos'))
    def game_line(date,label,a,b,value):
        return f'<div class="game"><div><time datetime="{date}Z">{stamp(date)}</time>{site.link(site.pair(label,a,b),a+" vs "+b)}</div><b>{esc(value)}</b></div>'
    def show_rows(rows):
        return ''.join(rows[:5])+('<details><summary>'+t('Show more','Ver más')+' (+'+str(len(rows)-5)+')</summary>'+''.join(rows[5:])+'</details>' if len(rows)>5 else '')
    def league_report(k,label,rows,fixtures,checks):
        tennis=k=='tennis'
        text=f'<div class="league"><div class="mast"><h3>{esc(label)}</h3><span class="mini">{check_text(checks)}</span></div>'
        recent=[g for g in rows if g[0][:10]>=ago(6)]
        prior=[g for g in rows if ago(13)<=g[0][:10]<ago(6)]
        if recent:
            text+='<p>'+t(f'Finals in the last seven UTC dates: {len(recent)}.',f'Partidos finalizados en las últimas siete fechas UTC: {len(recent)}.')
            if not tennis:
                av=mean(g[5] for g in recent)
                text+=t(f' Both sides combined for {fmt(av)} {unit(k)} per game.',f' Ambos equipos sumaron {fmt(av)} {unit(k)} por partido.')
                if len(prior)>=3 and len(recent)>=3:
                    old=fmt(mean(g[5] for g in prior))
                    text+=t(f' The previous seven dates averaged {old} across {len(prior)} games.',f' En las siete fechas anteriores la media fue de {old} en {len(prior)} partidos.')
                else:text+=t(' The previous week has too few results for a comparison.',' Faltan resultados para comparar con la semana anterior.')
            text+='</p>'
        elif not rows and not fixtures:
            return text+'<p>'+t('No finals in the 30-day window or scheduled starts in the next 48 hours on file.','Sin resultados registrados en 30 días ni inicios en las próximas 48 horas.')+'</p></div>'
        elif rows:text+='<p>'+t('No results collected in the latest seven dates.','Sin resultados en las últimas siete fechas.')+'</p>'
        if rows or fixtures:
            text+='<div class="cols"><div><h4>'+t('Scheduled · next 48 hours','Programados · próximas 48 horas')+'</h4>'
            text+=show_rows([game_line(date,label,a,b,'↗') for date,_,a,b in fixtures]) or '<p class="mini">'+t('No upcoming starts captured for this window.','Sin partidos programados registrados en este período.')+'</p>'
            text+='</div><div><h4>'+t('Latest finals','Últimos resultados')+'</h4>'
            finals=[]
            for date,_,a,b,m,total in rows[:10]:
                if tennis:
                    if m<0:a,b=b,a
                    finals.append(game_line(date,label,a,b,t('1st won','Ganó 1.º')))
                else:finals.append(game_line(date,label,a,b,f'{(total+m)//2}–{(total-m)//2}'))
            text+=(show_rows(finals) or '<p class="mini">'+t('Awaiting results.','Sin resultados aún.')+'</p>')+'</div></div>'
        history=defaultdict(list)
        for date,_,a,b,m,total in rows:
            history[a].append((m,total))
            history[b].append((-m,total))
        qualified={n:v[:5] for n,v in history.items() if len(v)>=3}
        def participant(n):return site.link(site.team(label,n),n)
        def rec(v):
            return '–'.join(str(sum(1 for d,_ in v if site.result(d)==x)) for x in 'WLD')
        rating={n:Fraction(sum(d>0 for d,_ in v),len(v)) for n,v in qualified.items()}
        def leaders(values,high,kind,formatval):
            best=(max if high else min)(values.values())
            winners=sorted(n for n in values if values[n]==best)
            links=[participant(n)+' · '+rec(qualified[n]) for n in winners]
            more='<details><summary>+'+str(len(links)-2)+t(' tied',' empatados')+'</summary>'+'<br>'.join(links[2:])+'</details>' if len(links)>2 else ''
            return f'<div><small>{kind}</small><p class="num">{formatval(best)}</p><strong>'+'<br>'.join(links[:2])+'</strong>'+more+'</div>'
        if len(qualified)>=2:
            text+='<h4>'+t('Recent rankings','Clasificación reciente')+'</h4><p class="mini">'+t(f'{len(qualified)} eligible · wins–losses–ties · last 3 to 5 finals',f'{len(qualified)} participantes · victorias–derrotas–empates · últimos 3 a 5 resultados')+'</p><div class="duo">'
            pct=lambda x:fmt(x*100)+'%'
            if len(set(rating.values()))>1:
                text+=leaders(rating,True,t('Highest win rate','Más victorias (%)'),pct)+leaders(rating,False,t('Lowest win rate','Menos victorias (%)'),pct)
            else:text+='<div>'+t('All win rates tied','Todos empatados')+' · '+pct(next(iter(rating.values())))+'</div>'
            if not tennis:
                for sign,desc in [(1,t('Most scored','Más anotados')),(-1,t('Fewest allowed','Menos recibidos'))]:
                    vals={n:Fraction(sum(s+sign*d for d,s in v),2*len(v)) for n,v in qualified.items()}
                    text+=leaders(vals,sign==1,desc+' / '+t('game','partido'),fmt)
            text+='</div>'
        elif rows:
            text+='<p class="mini">'+t('Rankings open when at least two participants have three finals each in 30 days.','Para clasificar se requieren dos participantes con tres resultados cada uno en 30 días.')+'</p>'
        for sign,title in [(1,t('Winning runs','Rachas de victorias')),(-1,t('Losing runs','Rachas de derrotas'))]:
            streaks=[(len(list(takewhile(lambda g:g[0]*sign>0,v))),name) for name,v in history.items()]
            streaks=sorted(((-n,name) for n,name in streaks if n>=2))
            if streaks:
                text+='<h4>'+title+'</h4>'+show_rows([f'<div class="game">{participant(name)}<b>{-n}</b></div>' for n,name in streaks])
        return text+'</div>'
    articles=[];buttons=[];count=0;starts=0
    threshold=(dt.datetime.fromisoformat(site.now)+dt.timedelta(hours=48)).isoformat(timespec='minutes')
    for k,sport in sports.items():
        data=site.load(k)
        games=defaultdict(list);events=defaultdict(list);checks=defaultdict(list)
        for row in sorted(data.get('games',{}).values(),reverse=True):
            if ago(29)<=row[0][:10]<=ago(0):games[row[1]].append(row)
        for group in data.get('fixtures',{}).values():
            for row in group:
                if site.now<row[0]<=threshold and row[2]!=row[3]:events[row[1]].append(row)
        for key,when in data.get('checks',{}).items():
            if key in site.leagues[k]:checks[site.leagues[k][key]].append(when)
        total=sum(map(len,games.values()))
        count+=total;starts+=sum(map(len,events.values()))
        buttons.append(f'<a href="#{k}">{esc(sport)}<span>{total} '+t('finals · 30 days','finales · 30 días')+'</span></a>')
        head=f'<article id="{k}"><div class="mast"><h2>{esc(sport)}</h2><a href="#brief">'+t('All sports','Todos')+' ↑</a></div>'
        head+='<div class="tools">'+site.link(site.field(k),t('Profiles & matchups','Perfiles y duelos (EN)'))+site.link('/'+k+'.html#league',t('Full schedule & injuries','Calendario y lesiones (EN)'))+'</div>'
        articles.append(head+''.join(league_report(k,l,games[l],sorted(events[l]),checks[l]) for l in dict.fromkeys(site.leagues[k].values()))+'</article>')
    title=t('Daily sports research','Análisis deportivo diario')
    desc=t('Compare schedules, latest scores, winning and losing streaks, scoring averages and matchup records across eight sports categories.','Consulta horarios, resultados, rachas, promedios de anotación y enfrentamientos de ocho categorías deportivas.')
    body='<section><div class="mast"><small>'+t('Report built','Informe generado')+' · '+stamp(site.now)+'</small>'+site.link(t(paths['es'],paths['en']),t('Español','English'))+'</div>'
    body+='<h1>'+title+'</h1><p class="lead">'+t(f'{count} collected finals in 30 days. {starts} scheduled starts on file for the 48 hours after this report. Choose a sport to see which results are available.',f'{count} resultados en 30 días. {starts} inicios registrados para las 48 horas posteriores al informe. Elige un deporte para consultar sus datos.')+'</p>'
    body+='<div class="mast"><div class="tools">'+site.link('#methods',t('How we calculate','Metodología'))+site.link('/scores.html',t('Live scoreboard','Marcador en vivo (EN)'))+'</div><button id="clock" hidden>'+t('Show my local time','Ver mi hora local')+'</button></div>'
    body+='<div class="strip">'+''.join(buttons)+'</div></section>'+''.join(articles)
    body+='<div id="methods" class="method"><h2>'+t('How we calculate','Metodología')+'</h2><p>'+t('Coverage rotates. We group collected finals by scheduled UTC start date, including the report date. The 48-hour schedule is a snapshot and may change. A missing fixture does not mean a league is idle. Tennis covers selected events only.','La cobertura rota. Agrupamos los resultados por fecha de inicio programada en UTC, incluida la fecha del informe. El calendario de 48 horas puede cambiar. Si falta un encuentro, la liga puede seguir activa. Solo se incluyen algunos torneos de tenis.')+'</p><p>'+t('Each competition is separate. Win rate is wins divided by all recent finals including draws. Scoring and defense use the same three to five games. Weekly scoring compares combined totals with at least three games in each period. Streaks count consecutive wins or losses in the last 30 dates of collected results, ending at the most recent final. A tie breaks a run. Gaps can affect every measure.','Cada competición se analiza por separado. El porcentaje de victorias incluye los empates en el denominador. Ataque y defensa usan los mismos tres a cinco partidos. Se comparan los totales semanales con al menos tres partidos por período. Las rachas cuentan victorias o derrotas consecutivas hasta el último resultado registrado en 30 fechas. Un empate corta la racha. Pueden faltar partidos.')+'</p><p class="sources">'+t('Results and fixtures','Datos y calendario')+' · <a href="https://the-odds-api.com/">The Odds API</a>. '+t('Calculations by Winning4U Picks. Public research contains no member picks.','Cálculos de Winning4U Picks. Las selecciones privadas no aparecen en el informe.')+'</p></div>'
    shell=Path('futbol-xg.html' if es else 'nba.html').read_text()
    hdr=site.absolute(shell[shell.index('<body>'):shell.index('<main>')])
    hdr=site.nav(hdr) if not es else hdr.replace('<nav>','<nav><a href="/diario.html">Análisis diario</a>')
    foot=site.absolute(shell[shell.index('<footer>'):])
    structured={'@context':'https://schema.org','@type':'CollectionPage','url':url,'name':title,'description':desc,'inLanguage':lang,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'},'mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i,'url':url+'#'+k,'name':s} for i,(k,s) in enumerate(sports.items(),1)]}}
    tags=''.join(f'<link rel="alternate" hreflang="{code}" href="{site.base+p}">' for code,p in {**paths,'x-default':paths['en']}.items())
    script="""<script>
const btn=document.querySelector('#clock'),times=[...document.querySelectorAll('#brief time')],utc=times.map(el=>el.textContent),localLabel=btn.textContent;
const format=new Intl.DateTimeFormat(document.documentElement.lang,{dateStyle:'medium',timeStyle:'short'});
let local=false;
if(times.length)btn.hidden=false;
btn.onclick=()=>{local=!local;times.forEach((el,i)=>el.textContent=local?format.format(new Date(el.dateTime)):utc[i]);btn.textContent=local?(document.documentElement.lang==='es'?'Ver UTC':'Show UTC')+' · '+format.resolvedOptions().timeZone:localLabel};
</script>"""
    target=site.out/path[1:]
    target.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | {t('Scores, form & streaks','Resultados y rachas')} | Winning4U Picks</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}">{tags}<meta property="og:title" content="{title}"><meta property="og:url" content="{url}"><meta property="og:description" content="{desc}">
<link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/archive.css"><link rel="stylesheet" href="/daily.css">
<style>{site.consent}</style><script type="application/ld+json">{json.dumps(structured)}</script><script defer src="/analytics.js"></script></head>
{hdr}<main id="brief">{body}</main>{script}{foot}''',encoding='utf8')
    site.urls.add(url)
