"""Build public, bilingual 48-hour previews from saved data only."""
from collections import defaultdict
from datetime import date,datetime,timedelta
from html import escape as esc
from itertools import takewhile
from pathlib import Path
from statistics import mean
import json
import power_rankings as power
import trends

def hub(es):return '/previas.html' if es else '/previews.html'
def route(site,stamp,l,a,b,es=False):
    return site.path('previas' if es else 'previews',l,*sorted((a,b)),stamp)
def upcoming(site,stamp):
    return site.now<stamp<=(datetime.fromisoformat(site.now)+timedelta(hours=48)).isoformat(timespec='minutes')

def build(site,es):
    def t(a,b):return b if es else a
    def fmt(v):return f'{v:.2f}'.replace('.',t('.',','))
    link=site.link
    lang=t('en','es')
    root=hub(es)
    names=site.sports.copy()
    if es:names.update(ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario',soccer='Fútbol',tennis='Tenis')
    src=Path('futbol-xg.html' if es else 'nba.html').read_text()
    header=site.absolute(src[src.index('<body>'):src.index('<main>')])
    header=site.nav(header) if not es else header.replace('<nav>','<nav><a href="/previas.html">Previas</a><a href="/diario.html">Análisis diario</a><a href="/tendencias.html">Tendencias</a><a href="/clasificaciones.html">Clasificaciones</a>')
    foot=site.absolute(src[src.index('<footer>'):])
    title=t('Daily matchup previews','Previas deportivas del día')
    def clock(d):return f'<time datetime="{d}Z">{d.replace("T"," ")} UTC</time>'
    def save(paths,name,desc,body,eligible,items,stamp=None):
        url=site.base+paths[lang]
        if eligible:site.urls.add(url)
        robots='' if eligible else '<meta name="robots" content="noindex,follow">'
        links=''.join(f'<link rel="alternate" hreflang="{c}" href="{site.base+paths[key]}">' for c,key in [('en','en'),('es','es'),('x-default','en')])
        crumbs=[('/',t('Home','Inicio'))]+([(root,title)] if stamp else [])
        trail=' / '.join(link(p,v) for p,v in crumbs)
        switch=link(paths[t('es','en')],t('Español','English'))
        page={'@type':'WebPage' if stamp else 'CollectionPage','url':url,'name':name,'description':desc,'inLanguage':lang,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'}}
        if stamp:page['about']=items
        else:page['mainEntity']={'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i,'url':site.base+p,'name':v} for i,(p,v) in enumerate(items,1)]}
        ld=json.dumps({'@context':'https://schema.org','@graph':[page,{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':v,'item':site.base+p} for i,(p,v) in enumerate(crumbs+[(paths[lang],name)],1)]}]}).replace('<',r'\u003c')
        target=site.out/paths[lang][1:]
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(name)} | Winning4U Picks</title><meta name="description" content="{esc(desc)}">{robots}
<link rel="canonical" href="{url}">{links}<meta property="og:title" content="{esc(name)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/archive.css"><link rel="stylesheet" href="/previews.css"><style>{site.consent}</style><script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script><script defer src="/previews.js"></script></head>
{header}<main id="pre"><div class="switch"><div>{trail}</div>{switch}</div>{body}
<p class="sources">{t('Source','Fuente')} · <a href="https://the-odds-api.com/">The Odds API</a> · {t('Collected results and scheduled starts. Coverage rotates and may be incomplete. Confirm times with the organizer. No member picks appear here.','Resultados recopilados e inicios programados. La cobertura rota y puede ser incompleta. Confirma el horario con el organizador. No se publican selecciones privadas.')}</p></main>{foot}''',encoding='utf8')
    def resources(k):
        return '<div class="related">'+link(('/diario.html' if es else '/daily.html')+'#'+k,t('Daily results','Resultados'))+link(trends.route(k,es),t('Trends','Tendencias'))+link(power.route(k,es),t('Power rankings','Clasificaciones'))+link('/'+k+'.html#league',t('Schedule & injuries','Calendario y lesiones (EN)'))+'</div>'
    def opponent(g,n):return g[3] if g[2]==n else g[2]
    def margin(g,n):return g[4] if g[2]==n else -g[4]
    def form(n,rows):
        return [('W' if not es else 'G') if margin(g,n)>0 else t('L','P') if margin(g,n)<0 else t('D','E') for g in rows]
    def game(n,g,ten):
        d=margin(g,n)
        score=form(n,[g])[0]+('' if ten else f' {(g[5]+d)//2}–{(g[5]-d)//2}')
        return '<div class="finish"><div><span>'+g[0][:10]+'</span>'+link(site.pair(g[1],n,opponent(g,n)),opponent(g,n))+'</div><b>'+score+'</b></div>'
    def fixture(k,f,rows,ratings,checked):
        start,l,a,b=f
        ten=k=='tennis'
        paths={c:route(site,start,l,a,b,c=='es') for c in ['en','es']}
        histories=[[g for g in rows if n in g[2:4]][:5] for n in (a,b)]
        meetings=[g for g in rows if {a,b}==set(g[2:4])]
        eligible=min(map(len,histories))>=3
        heading=a+' vs '+b
        name=f'{heading} | {l} '+t('preview','previa')+' · '+start[:10]
        desc=t(f'{l} matchup scheduled for {start.replace("T"," ")} UTC. Compare recent results and meetings for {heading}.',f'{l} · Partido programado para {start.replace("T"," ")} UTC. Consulta resultados y antecedentes de {heading}.')
        body='<small>'+esc(l)+' / '+t('Match preview','Previa')+'</small><h1>'+esc(a)+' <em>vs</em> '+esc(b)+'</h1>'
        body+='<div class="kick" data-event="'+start+'Z">'+clock(start)+'</div><p class="past" hidden>'+t('The scheduled time has passed. This is the pregame snapshot.','Ya pasó la hora prevista. Esta es la previa del partido.')+'</p>'
        body+='<p class="mini">'+t('Feed checked','Consulta de datos')+' · '+checked+'</p>'
        def row(title,vals):
            return '<tr><td>'+esc(str(vals[0]))+'</td><th scope="row">'+title+'</th><td>'+esc(str(vals[1]))+'</td></tr>'
        def avg(n,gs,sign):return mean((g[5]+sign*margin(g,n))/2 for g in gs)
        if eligible:
            if ten:
                text=t('Wins in each recent sample','Victorias en cada muestra')+' · '+', '.join(f'{n} {sum(margin(g,n)>0 for g in gs)}/{len(gs)}' for n,gs in zip((a,b),histories))+'.'
            else:
                unit={'nhl':t('goals','goles'),'soccer':t('goals','goles'),'mlb':t('runs','carreras')}.get(k,t('points','puntos'))
                parts=[f'{n} '+t('averaged','promedió')+f' {fmt(avg(n,gs,1))} {unit} '+t('per game and allowed','por partido y recibió')+f' {fmt(avg(n,gs,-1))} '+t('across','en')+f' {len(gs)} '+t('finals','partidos')+'.' for n,gs in zip((a,b),histories)]
                text=' '.join(parts)
            body+='<p class="lead">'+esc(text)+'</p>'
        else:body+='<p class="lead">'+t('Limited history. A full comparison needs three recorded finals per side.','Historial limitado. La comparación completa requiere tres resultados por participante.')+'</p>'
        body+='<table><caption>'+t('Up to five latest finals · newest first','Hasta cinco resultados · más reciente primero')+'</caption><thead><tr><th>'+esc(a)+'</th><th>'+esc(l)+'</th><th>'+esc(b)+'</th></tr></thead><tbody>'
        forms=[form(n,gs) for n,gs in zip((a,b),histories)]
        body+=row(t('Form','Forma'),[' · '.join(s) or '—' for s in forms])
        body+=row(t('Run in sample','Racha en la muestra'),[s[0]+str(len(list(takewhile(lambda v:v==s[0],s)))) if s else '—' for s in forms])
        if not ten:
            for sign,cap in [(1,t('Scored / game','A favor por partido')),(-1,t('Allowed / game','En contra por partido'))]:
                body+=row(cap,[fmt(avg(n,gs,sign)) if gs else '—' for n,gs in zip((a,b),histories)])
        def rating(n):
            if n not in ratings:return '—'
            return fmt(ratings[n]['power'])+(' *' if ratings[n]['games']<5 else '')
        body+=row(t('Power / 100','Índice / 100'),[rating(n) for n in (a,b)])
        body+=row(t('Last start','Último inicio'),[gs[0][0][:10] if gs else '—' for gs in histories])
        body+=row(t('Clear dates','Días intermedios'),[max(0,(date.fromisoformat(start[:10])-date.fromisoformat(gs[0][0][:10])).days-1) if gs else '—' for gs in histories])
        body+='</tbody></table><p class="mini">'+t('W win · L loss · D draw. * Provisional rating. A dash means insufficient data. Clear dates count empty UTC dates between the last collected start and this fixture. Missing or intervening games can change actual rest.','G victoria · P derrota · E empate. * Índice provisional. Una raya indica datos insuficientes. Días intermedios cuenta fechas UTC vacías entre el último inicio registrado y el encuentro. Otros partidos pueden alterar el descanso real.')+'</p>'
        body+='<h2>'+t('Head to head','Cara a cara')+'</h2>'
        if meetings:
            body+='<p>'+t('From the perspective of ','Desde la perspectiva de ')+esc(a)+' · '+str(len(meetings))+t(' recorded',' registrados')+'</p>'+''.join(game(a,g,ten) for g in meetings[:5])
        else:body+='<p>'+t('No prior meeting in this archive.','Sin enfrentamientos previos en este archivo.')+'</p>'
        body+='<p>'+link(site.pair(l,a,b),t('Full matchup record →','Historial del duelo (EN) →'))+'</p><h2>'+t('Recent opponents','Rivales recientes')+'</h2><div class="sides">'
        for n,gs in zip((a,b),histories):
            body+='<div class="side"><h3>'+link(site.team(l,n),n)+'</h3>'+(''.join(game(n,g,ten) for g in gs) or '<p>'+t('No finals recorded.','Sin resultados.')+'</p>')+'</div>'
        body+='</div>'+resources(k)
        save(paths,name,desc,body,eligible,[{'@type':'Person' if ten else 'SportsTeam','name':n} for n in [a,b]],start)
        return '<a class="event" href="'+paths[lang]+'" data-event="'+start+'Z"><small>'+esc(l)+'</small><strong>'+esc(heading)+' ↗</strong>'+clock(start)+'</a>'
    sections=[];buttons=[];items=[];count=0
    for k,sport in names.items():
        data=site.load(k)
        results=defaultdict(list)
        for g in sorted(data.get('games',{}).values(),reverse=True):
            if g[0]<=site.now:results[g[1]].append(g)
        games={}
        for key,events in data.get('fixtures',{}).items():
            for start,l,a,b in events:
                if upcoming(site,start) and a and b and a!=b:
                    games[start,l,a,b]=data.get('checks',{}).get(key,'')[:16].replace('T',' ')+' UTC'
        ratings={};cards=[]
        for f,checked in sorted(games.items()):
            l=f[1]
            if l not in ratings:ratings[l]=power.calculate(results[l],date.fromisoformat(site.now[:10]),k=='tennis')[0]
            cards.append(fixture(k,f,results[l],ratings[l],checked))
        latest=max(data.get('checks',{}).values(),default='')[:16].replace('T',' ')
        checked=t('Most recent check in this sport','Última consulta del deporte')+' · '+latest+' UTC' if latest else t('Awaiting coverage','Sin cobertura aún')
        count+=len(cards)
        items.append((root+'#'+k,sport))
        buttons.append('<a href="#'+k+'">'+esc(sport)+' <span>'+str(len(cards))+'</span></a>')
        empty=t('No upcoming starts saved in this window. Check the schedule for additional games.','Sin inicios guardados para este período. Consulta el calendario para ver otros partidos.')
        sections.append(f'<section id="{k}"><h2>{esc(sport)}</h2><p class="mini">{checked}</p><div class="events">'+''.join(cards)+'</div><p class="empty"'+(' hidden' if cards else '')+'>'+empty+'</p>'+resources(k)+'</section>')
    body='<small>Winning4U · '+t('48-hour schedule','Calendario de 48 horas')+'</small><h1>'+title+'</h1><p class="lead">'+t('Compare form, scoring, opponents and gaps between games. Select a sport to see what the latest refresh captured.','Compara forma, anotación, rivales y pausas entre partidos. Elige un deporte para ver los datos de la última actualización.')+'</p>'
    body+='<p class="mini">'+t('Snapshot','Informe')+' · '+site.now.replace('T',' ')+' UTC</p><div class="jump">'+''.join(buttons)+'</div>'
    body+='<p class="status"'+(' hidden' if count else '')+'>'+t('No scheduled games are available in this snapshot. This does not mean there are no games today.','No hay partidos programados en este informe. Puede haber partidos hoy.')+'</p>'+''.join(sections)
    save({'en':hub(False),'es':hub(True)},title,t('Explore upcoming fixtures, team and player form, previous meetings and scoring comparisons across eight sports categories.','Consulta próximos partidos, forma de equipos y jugadores, enfrentamientos y comparaciones en ocho categorías deportivas.'),body,count>0,items)
