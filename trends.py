"""Offline trend reports. All source rows are collected finals, never scheduled fixtures."""
from collections import defaultdict
from datetime import date,timedelta
from statistics import mean,pstdev
from html import escape as esc
from pathlib import Path
import hashlib,json,board,history as research

def route(key='',es=False):
    return ('/tendencias' if es else '/trends')+('-'+key if key else '')+'.html'

def anchor(label,name):
    return 'p-'+hashlib.sha256(json.dumps([label,name]).encode()).hexdigest()[:14]

def season(label,stamp):
    y,m=map(int,stamp[:7].split('-'))
    if label in ('ATP','WTA','MLB','WNBA'):return str(y)
    start=y-int(m<7)
    return f'{start}/{str(start+1)[-2:]}'

def collect(rows,lines=None):
    teams=defaultdict(list)
    for source in sorted(rows):
        stamp,label,a,b,d,total=source
        for player,margin,home in ((a,d,True),(b,-d,False)):
            history=teams[player]
            gap=(date.fromisoformat(stamp[:10])-date.fromisoformat(history[-1][0][:10])).days if history else None
            history.append((stamp,margin,home,gap,(total+margin)/2,b if home else a,(lines or {}).get(id(source),{})))
    return teams

def record(games):
    if not games:return '—'
    ds=[g[1] for g in games]
    return '–'.join(map(str,(sum(x>0 for x in ds),sum(x<0 for x in ds),ds.count(0))))

def render(site,es):
    def t(a,b):return b if es else a
    def num(v):return f'{v:.2f}'.replace('.',t('.',','))
    def avg(items):
        items=list(items)
        return num(mean(items)) if items else '—'
    def pct(a,b):return num(100*a/b)+'%' if b else '—'
    def spread(games):
        return num(pstdev([g[4] for g in games])) if len(games)>=3 else '—'
    def link(path,name):return site.link(path,name)
    def chip(label,value):
        return '<div class="chip"><span>'+esc(label)+'</span><strong>'+esc(str(value))+'</strong></div>'
    def table(headers,records):
        return '<div class="scroll" tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+esc(v)+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr><th scope="row">'+esc(r[0])+'</th>'+''.join('<td>'+esc(str(x))+'</td>' for x in r[1:])+'</tr>' for r in records)+'</tbody></table></div>'
    names=site.sports.copy()
    if es:names.update(soccer='Fútbol',tennis='Tenis',ncaab='Baloncesto universitario',ncaaf='Fútbol americano universitario')
    lang=t('en','es')
    root=route('',es)
    archive=board.read().get('reference',{})
    hub=t('Sports betting trends & historical results','Tendencias de apuestas deportivas y resultados históricos')
    src=Path('futbol-xg.html' if es else 'nba.html').read_text()
    hdr=site.absolute(src[src.index('<body>'):src.index('<main>')])
    hdr=hdr.replace('<nav>','<nav><a href="/diario.html">Análisis diario</a><a href="/tendencias.html">Tendencias</a>') if es else site.nav(hdr)
    hdr=hdr.replace('href="'+root+'"','href="'+root+'" aria-current="page"')
    foot=site.absolute(src[src.index('<footer>'):])
    def save(key,title,desc,body,items,index=True):
        path=route(key,es);url=site.base+path
        if index:site.urls.add(url)
        alt=''.join(f'<link rel="alternate" hreflang="{code}" href="{site.base+route(key,code=="es")}">' for code in ['en','es','x-default'])
        trail=[('/',t('Home','Inicio'))]+([(root,hub)] if key else [])
        crumbs=' / '.join(link(p,n) for p,n in trail)
        def listing(ls):return [{'@type':'ListItem','position':i,'url':site.base+p,'name':v} for i,(p,v) in enumerate(ls,1)]
        graph=[{'@type':'CollectionPage','url':url,'name':title,'description':desc,'inLanguage':lang,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'},'mainEntity':{'@type':'ItemList','itemListElement':listing(items)}},
               {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':v,'item':site.base+p} for i,(p,v) in enumerate(trail+[(path,title)],1)]}]
        ld=json.dumps({'@context':'https://schema.org','@graph':graph}).replace('<',r'\u003c')
        meta='' if index else '<meta name="robots" content="noindex,follow">'
        switch=link(route(key,not es),t('Español','English'))
        sources=t('Source: collected finals from','Fuente: resultados recopilados de')+' <a href="https://the-odds-api.com/">The Odds API</a>. '+t('Calculated by Winning4U Picks. Coverage rotates and gaps are possible. All dates use scheduled starts in UTC.','Cálculos de Winning4U Picks. La cobertura es variable y puede haber lagunas. Las fechas corresponden al inicio programado en UTC.')
        (site.out/path[1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Winning4U Picks</title><meta name="description" content="{esc(desc)}">{meta}
<link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/archive.css"><link rel="stylesheet" href="/trends.css"><style>{site.consent}#trends .person details summary{{cursor:pointer;color:var(--lime);padding:12px 0}}#trends .lookup select{{max-width:230px}}#trends .person>summary{{flex-wrap:wrap}}</style>
<script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script></head>{hdr}
<main id="trends"><div class="top"><div>{crumbs}</div>{switch}</div><small>Winning4U / {t('Research','Análisis')}</small>
<h1>{esc(title)}</h1><p class="lead">{esc(desc)}</p>{body}<p class="sources">{sources}</p></main>
<script>
for(const box of document.querySelectorAll('.lookup')){{
 const input=box.querySelector('input'),count=box.querySelector('output'),entries=box.querySelectorAll('.person');
 const fold=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().trim();
 input.oninput=()=>{{let n=0;for(const d of entries){{d.hidden=!fold(d.querySelector('b').textContent).includes(fold(input.value));if(!d.hidden)n++}}count.textContent=n+' / '+entries.length}};
 input.hidden=false;
 const choice=document.createElement('select');
 const choices={json.dumps(t(['Archive','Last 5','Last 10','Last 20'],['Archivo','Últimos 5','Últimos 10','Últimos 20']))};
 choices.forEach((label,i)=>choice.add(new Option(label,i)));
 choice.setAttribute('aria-label',"{t('Form window','Tramo de resultados')}");
 input.after(choice);
 for(const d of entries)d.dataset.full=d.querySelector('summary span').textContent;
 choice.onchange=()=>{{for(const d of entries){{
 const j=Number(choice.value);
 const cells=d.querySelectorAll('table')[0].tBodies[0].rows[j-1]?.cells;
 d.querySelector('summary span').textContent=j?cells[2].textContent+' · N='+cells[1].textContent:d.dataset.full;
 }}}};
}}
function reveal(){{const d=document.getElementById(location.hash.slice(1));if(d?.matches('details.person')){{d.open=true;d.scrollIntoView()}}}}
addEventListener('hashchange',reveal);reveal();
</script>{foot}''',encoding='utf8')

    def metrics(games,ten):
        res=[record(games),pct(sum(g[1]>0 for g in games),len(games))]
        if not ten:res+=[avg(g[4] for g in games),avg(g[4]-g[1] for g in games),avg(g[1] for g in games)]
        return res
    def cols(ten):
        return [t('W–L–T','G–P–E'),t('Win %','Victorias %')]+([] if ten else [t('For','A favor'),t('Against','En contra'),t('Margin','Margen')])
    def person(l,n,games,ten,baseline):
        text=f'<details class="person" id="{anchor(l,n)}"><summary><b>{esc(n)}</b><span>{record(games)}</span></summary>'
        text+='<div class="chips">'+chip(t('Last five','Últimos cinco'),record(games[-5:]))+chip(t('Win rate','Victorias'),pct(sum(g[1]>0 for g in games),len(games)))
        if not ten:
            text+=chip(t('Avg winning margin','Ventaja al ganar'),avg(g[1] for g in games if g[1]>0))+chip(t('Avg losing margin','Desventaja al perder'),avg(-g[1] for g in games if g[1]<0))
            text+=chip(t('Scoring deviation','Desviación anotadora'),spread(games))+chip(t('Scoring vs league','Anotación vs liga'),num(mean(g[4] for g in games)-baseline))
        text+='</div>'
        text+=research.panel(games,ten,t,table,metrics,cols,record,es)
        parts=[(t('Archive','Archivo'),games)]
        if not ten:parts+=[(t('Home','Local'),[g for g in games if g[2]]),(t('Away','Visitante'),[g for g in games if not g[2]])]
        parts+=[(t('Same date','Misma fecha'),[g for g in games if g[3]==0]),(t('Next date','Día siguiente'),[g for g in games if g[3]==1]),(t('1–2 days off','1–2 días libres'),[g for g in games if g[3] in (2,3)]),(t('3+ days off','3+ días libres'),[g for g in games if g[3]!=None and g[3]>=4])]
        for period in sorted({season(l,g[0]) for g in games},reverse=True):
            parts.append((period,[g for g in games if season(l,g[0])==period]))
        for month in sorted({g[0][:7] for g in games},reverse=True):
            parts.append((month,[g for g in games if g[0][:7]==month]))
        text+=table([t('Split','Grupo')]+cols(ten),[[title]+metrics(rows,ten) for title,rows in parts if rows])
        return text+'<p>'+link(site.team(l,n),t('Results and opponents →','Resultados y rivales (EN) →'))+'</p></details>'

    def league(label,rows,ten,group,checks,k):
        text=f'<article id="{group}"><h2>{esc(label)}</h2>'
        if checks:text+='<p class="mini">'+t('Last check','Última consulta')+' · '+max(checks)[:16].replace('T',' ')+' UTC</p>'
        if not rows:return text+'<p>'+t('Waiting for collected finals.','A la espera de resultados.')+'</p></article>'
        teams=collect(rows,lines)
        allgames=[g for items in teams.values() for g in items]
        baseline=mean(g[4] for g in allgames)
        text+='<p class="mini">'+t('Recorded dates','Fechas registradas')+' · '+rows[0][0][:10]+' – '+rows[-1][0][:10]+'</p>'
        text+='<div class="chips">'+chip(t('Finals','Resultados'),len(rows))+chip(t('Players','Jugadores') if ten else t('Teams','Equipos'),len(teams))
        if not ten:
            unit={'soccer':t('goals','goles'),'nhl':t('goals','goles'),'mlb':t('runs','carreras')}.get(k,t('points','puntos'))
            text+=chip(t('Per team','Por equipo')+' · '+unit,num(baseline))+chip(t('Mean absolute margin','Margen absoluto medio'),avg(abs(r[4]) for r in rows))
            home=sum(r[4]>0 for r in rows);away=sum(r[4]<0 for r in rows);ties=len(rows)-home-away
            text+='</div><h3>'+t('Results by listed side','Resultados por lado asignado')+'</h3><div class="bars">'
            for name,v,cls in [(t('Home wins','Victorias locales'),home,'home'),(t('Away wins','Victorias visitantes'),away,'away'),(t('Ties','Empates'),ties,'draw')]:
                text+=f'<div class="bar {cls}"><span>{name}</span><i><em style="width:{100*v/len(rows):.4f}%"></em></i><strong>{v} · {pct(v,len(rows))}</strong></div>'
            text+='</div>'
            if len(rows)>=3:
                text+='<p>'+t(f'The listed home side averaged {avg((r[5]+r[4])/2 for r in rows)} {unit}, versus {avg((r[5]-r[4])/2 for r in rows)} for the away side.',f'El equipo local promedió {avg((r[5]+r[4])/2 for r in rows)} {unit} y el visitante {avg((r[5]-r[4])/2 for r in rows)}.')+'</p>'
        else:
            text+=chip(t('Repeat players','Con varios partidos'),sum(len(x)>1 for x in teams.values()))+'</div>'
        text+='<h3>'+t('Between starts','Entre partidos')+'</h3>'
        gaprows=[]
        for name,lo,hi in [(t('Same date','Misma fecha'),0,0),(t('Next date','Día siguiente'),1,1),(t('1–2 days off','1–2 días libres'),2,3),(t('3+ days off','3+ días libres'),4,10000)]:
            subset=[g for g in allgames if g[3] is not None and lo<=g[3]<=hi]
            if subset:gaprows.append([name,len(subset)]+metrics(subset,ten))
        text+=table([t('Gap','Pausa'),t('Starts','Inicios')]+cols(ten),gaprows) if gaprows else '<p>'+t('A second result for the same participant is needed to measure a gap.','Se necesita otro resultado del mismo participante para calcular la pausa.')+'</p>'
        text+='<h3>'+t('Monthly & season windows','Meses y temporadas')+'</h3>'
        periods=defaultdict(list)
        for g in rows:
            periods['S '+season(label,g[0])].append(g)
            periods[g[0][:7]].append(g)
        labels=[t('Period','Período'),t('Finals','Resultados')]+([t('Players','Jugadores'),t('Repeat players','Con varios partidos')] if ten else [t('Combined avg','Total medio'),t('Margin¹','Margen¹'),t('Home win %','Victorias locales %')])
        values=[]
        for period,grouped in sorted(periods.items(),reverse=True):
            if ten:
                participants=collect(grouped)
                val=[len(participants),sum(len(v)>1 for v in participants.values())]
            else:val=[avg(g[5] for g in grouped),avg(abs(g[4]) for g in grouped),pct(sum(g[4]>0 for g in grouped),len(grouped))]
            values.append([period,len(grouped)]+val)
        text+=table(labels,values)
        if not ten:
            text+='<h3>'+t('Pregame line coverage','Cobertura de líneas previas')+'</h3>'
            text+='<div class="chips">'+''.join(chip(title,str(sum(m in lines.get(id(r),{}) for r in rows))+' / '+str(len(rows))) for m,title in [('spreads',t('Spreads','Hándicaps')),('totals',t('Totals','Totales'))])+'</div>'
        text+='<h3>'+t('Player splits'  if ten else 'Team splits','Por jugador' if ten else 'Por equipo')+'</h3><p class="mini">'+t('Select a name for details. Records are wins–losses–ties.','Elige un nombre para ver victorias–derrotas–empates.')+'</p>'
        hint=t('Search','Buscar')+' · '+esc(label)
        text+=f'<div class="lookup"><input hidden type="search" placeholder="{hint}" aria-label="{hint}"><output aria-live="polite"></output>'
        text+=''.join(person(label,n,g,ten,baseline) for n,g in sorted(teams.items()))
        return text+'</div></article>'

    cards=[];hubitems=[];total=0
    for k,name in names.items():
        ten=k=='tennis';data=site.load(k)
        rows=sorted(data.get('games',{}).values())
        lines=research.matched(data.get('games',{}),archive,k,site.leagues[k])
        total+=len(rows)
        labels=list(dict.fromkeys(site.leagues[k].values()))
        path=route(k,es)
        hubitems.append((path,name))
        subtitle=t('Player form and match gaps','Forma y pausas') if ten else t('Home, away and scoring splits','Local, visitante y anotación')
        cards.append(site.tile(path,t(f'{len(rows)} finals',f'{len(rows)} resultados'),name,subtitle))
        title=t(name+' trends & historical results','Tendencias y resultados históricos de '+name)
        desc=t('Compare player records, schedule gaps and monthly match activity for selected ATP and WTA tournaments.','Compara resultados, pausas y actividad mensual en torneos seleccionados de la ATP y la WTA.') if ten else t(f'Compare {name} home and away records, scoring consistency, winning margins and results by schedule gap.',f'Compara en {name} el desempeño local y visitante, la regularidad anotadora, los márgenes y las pausas entre partidos.')
        desc=t(f'Explore {name} form across the last 5, 10 and 20 recorded games, streaks and head-to-head results.',f'Consulta la forma en {name} en los últimos 5, 10 y 20 partidos registrados, rachas y duelos directos.')
        if not ten:desc+=t(' Compare scoring and available pregame lines.',' Compara anotación y líneas previas disponibles.')
        body='<div class="actions">'+link(('/diario.html#' if es else '/daily.html#')+k,t('Daily research','Análisis diario'))+link(site.field(k),t('Matchups','Duelos (EN)'))+link('#method',t('Method','Método'))+'</div>'
        sections=[];items=[]
        for i,l in enumerate(labels):
            group='league-'+str(i)
            checks=[v for key,v in data.get('checks',{}).items() if site.leagues[k].get(key)==l]
            sections.append(league(l,[g for g in rows if g[1]==l],ten,group,checks,k))
            items.append((path+'#'+group,l))
        if len(items)>1:body+='<div class="actions">'+''.join(link(p,n) for p,n in items)+'</div>'
        body+='<p class="mini">'+research.guide(t,ten)+'</p>'
        body+=''.join(sections)
        body+='<article id="method"><h2>'+t('Reading the numbers','Cómo leer las cifras')+'</h2>'
        body+='<p>'+t('Win rates include ties in the denominator. A gap counts empty UTC dates between consecutive recorded starts in this competition. The first appearance has no gap. Missing events, other competitions and time zones can change actual rest. Each participant counts separately.','Las victorias se dividen entre todos los partidos, incluidos los empates. Las pausas cuentan fechas UTC vacías entre inicios registrados en esta competición. Se excluye el primer partido. Los eventos ausentes, otras competiciones y los husos horarios pueden alterar el descanso real. Se cuenta cada participante por separado.')+'</p>'
        if not ten:body+='<p>'+t('Home and away follow the feed, including possible neutral sites. For and against are per-game averages. Margin is scoring minus opponent scoring. ¹ Period margins use absolute differences, including zero for ties. Scoring deviation is the population standard deviation of team scores over at least three games. A lower value means more consistent scoring. Scoring vs league compares a team’s average to all team appearances in the competition.','Local y visitante siguen los datos del proveedor, incluso en posibles sedes neutrales. A favor y en contra son medias por partido. Margen es la diferencia a favor menos en contra. ¹ El margen por período usa diferencias absolutas, con cero para empates. La desviación típica poblacional se calcula con al menos tres anotaciones. Un valor menor indica más regularidad. La comparación con la liga usa la media de todas las participaciones.')+'</p>'
        body+='<p>'+t('S marks analysis windows, not official seasons. MLB, WNBA and tennis use calendar years. Other competitions use July through June. Periods can be partial. A dash means insufficient data.','S indica períodos de análisis, no temporadas oficiales. MLB, WNBA y tenis usan el año natural. Las otras competiciones abarcan julio a junio. Puede haber períodos incompletos. Una raya indica datos insuficientes.')+'</p></article>'
        save(k,title,desc,body,items,len(rows)>=3)
    intro=t('Explore scoring, home and away splits, results after short turnarounds and month-by-month form. Choose a sport to compare participants within each competition.','Explora anotación, resultados en casa y fuera, pausas cortas y evolución mensual. Elige un deporte para comparar participantes dentro de cada competición.')
    intro=t('Compare the last 5, 10 and 20 recorded results, streaks and head-to-head history. Open a sport and select a team or player.','Compara los últimos 5, 10 y 20 resultados registrados, rachas y duelos directos. Abre un deporte y elige un equipo o jugador.')
    save('',hub,intro,'<p class="mini">'+t(f'{total} archived finals',f'{total} resultados registrados')+' · '+site.now.replace('T',' ')+' UTC</p><p>'+t('Team reports include scoring, home and away splits, and spread and total records where matched lines exist. Coverage rotates.','Los informes de equipos incluyen anotación, local y visitante, hándicaps y totales con líneas disponibles. La cobertura es rotativa.')+'</p><div class="grid">'+''.join(cards)+'</div>',hubitems)
