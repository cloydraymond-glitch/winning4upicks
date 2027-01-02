"""Static competition guides and searchable recorded schedules. No API client."""
from collections import defaultdict
from datetime import datetime,timedelta
from html import escape as h
from pathlib import Path
from urllib.parse import urlencode
import json
import trends,power_rankings as power

# Each guide has a research question, an explanation, and a source for the official competition.
GUIDES={
'nfl':(
('NFL playoffs & Super Bowl','Playoffs de la NFL y Super Bowl'),
('How much does one close finish change the picture?','¿Cuánto cambia el análisis un partido muy ajustado?'),
('Separate one-score finishes from larger margins. A 24–21 win and a 35–10 win add one victory each, but the margins tell different stories. Before a playoff rematch, compare the previous meeting with the rest of each team’s sample. Check the Super Bowl venue separately from the listed home side.',
'Separa los partidos decididos por una anotación de los de mayor margen. Ganar 24–21 o 35–10 suma una victoria en ambos casos, pero los márgenes cuentan historias distintas. Antes de una revancha en playoffs, compara el duelo anterior con el resto de la muestra. Verifica la sede del Super Bowl aparte del equipo designado local.'),
[('NFL','https://www.nfl.com/playoffs/')]),
'nba':(
('NBA Finals & WNBA playoffs','Finales de la NBA y playoffs de la WNBA'),
('Why compare a series one game at a time?','¿Por qué analizar una serie partido a partido?'),
('A 20-point win followed by two one-point losses leaves a team ahead by 18 points overall but behind 1–2 in games. Count individual outcomes before looking at the scoring margin. Compare teams within the same league. The WNBA calendar and NBA season use separate windows below.',
'Una victoria por 20 puntos seguida de dos derrotas por uno deja un saldo de +18 puntos, pero el equipo va perdiendo 1–2 en partidos. Cuenta los resultados individuales antes de estudiar el margen. Compara equipos de la misma liga. La WNBA y la NBA tienen períodos distintos en este informe.'),
[('NBA','https://www.nba.com/playoffs'),('WNBA','https://www.wnba.com/')]),
'nhl':(
('Stanley Cup playoffs','Playoffs de la Stanley Cup'),
('What can a final score hide?','¿Qué puede ocultar el marcador final?'),
('A 4–2 finish can come from a 3–2 game with an empty-net goal. Check the scoring log before treating a two-goal margin as evidence of control. When comparing playoff opponents, separate the final winner from a regulation-only result.',
'Un 4–2 puede venir de un 3–2 con un gol a portería vacía. Revisa la secuencia de goles antes de interpretar el margen como dominio. Al comparar rivales de playoffs, distingue entre el ganador final y el resultado del tiempo reglamentario.'),
[('NHL','https://www.nhl.com/')]),
'mlb':(
('MLB postseason & World Series','Postemporada de MLB y Serie Mundial'),
('What changes between a season series and October?','¿Qué cambia entre la temporada regular y octubre?'),
('Start with the starting pitchers and the relief workload. A season average may include starts by pitchers outside the postseason rotation. Check which relievers worked on consecutive days. A full-game score cannot tell you who led through five innings.',
'Empieza por los lanzadores abridores y la carga de los relevistas. El promedio de temporada puede incluir aperturas de lanzadores fuera de la rotación de postemporada. Revisa qué relevistas trabajaron en días consecutivos. El resultado final no indica quién iba por delante tras cinco entradas.'),
[('MLB','https://www.mlb.com/postseason')]),
'ncaaf':(
('College Football Playoff & bowl games','College Football Playoff y partidos de bowl'),
('Is a listed home game really at home?','¿Se juega realmente en casa?'),
('Check the venue, the date of the last recorded game and roster availability. A bowl designation alone does not establish a team’s place in the playoff. Match the date and opponents to the official bracket before assigning a round.',
'Comprueba la sede, la fecha del último partido registrado y la disponibilidad de jugadores. La denominación bowl por sí sola no determina la posición en el playoff. Contrasta la fecha y los rivales con el cuadro oficial antes de asignar una ronda.'),
[('College Football Playoff','https://collegefootballplayoff.com/')]),
'ncaab':(
('March Madness & conference tournaments','March Madness y torneos de conferencia'),
('How should a short tournament run be interpreted?','¿Cómo interpretar una racha corta en un torneo?'),
('Keep men’s and women’s results separate. A conference tournament win and a national tournament win may appear under the same competition label. Compare opponents, rest and venue before combining them. A seed reflects bracket placement, while the power score uses recorded results.',
'Separa los resultados masculinos y femeninos. Una victoria en un torneo de conferencia y otra en el nacional pueden figurar bajo una misma etiqueta. Compara rivales, descanso y sede antes de agruparlas. La posición en el cuadro y el índice basado en resultados son medidas diferentes.'),
[('NCAA','https://www.ncaa.com/march-madness')]),
'soccer':(
('European leagues & UEFA Champions League','Ligas europeas y UEFA Champions League'),
('Can a team lose a match and still advance?','¿Puede perder un equipo y aun así clasificarse?'),
('Yes. In a two-leg tie, winning the first match 3–0 and losing the second 2–0 gives a 3–2 aggregate win. Verify the round and both legs before drawing conclusions. Domestic league results are grouped separately from the Champions League.',
'Sí. En una eliminatoria a doble partido, ganar la ida 3–0 y perder la vuelta 2–0 da una victoria global de 3–2. Comprueba la ronda y los dos partidos antes de sacar conclusiones. Las ligas nacionales se agrupan por separado de la Champions League.'),
[('UEFA','https://www.uefa.com/uefachampionsleague/')]),
'tennis':(
('ATP & WTA tournaments','Torneos ATP y WTA'),
('Which matches belong in a tournament comparison?','¿Qué partidos conviene comparar en un torneo?'),
('Check tour, surface and round before comparing players. A hard-court meeting can offer limited evidence for a clay match. Check the draw for retirements and walkovers. The archive reports match winners only and does not infer set scores, surfaces or rounds.',
'Comprueba circuito, superficie y ronda antes de comparar tenistas. Un duelo en pista dura puede aportar poca información para uno en tierra batida. Consulta las retiradas e incomparecencias en el cuadro. El archivo muestra ganadores sin deducir marcadores de sets, superficies ni rondas.'),
[('ATP','https://www.atptour.com/'),('WTA','https://www.wtatennis.com/tournaments')])}

def path(i,k=''):
    root=['/seasons','/temporadas'][i]
    return root+('/'+k if k else '')+'.html'

def competition(k,key,label):
    if k!='tennis' or not key:return label
    return label+' · '+key.split('_',2)[-1].replace('_',' ').title().replace('Us Open','US Open')

def gather(site,k):
    data=site.load(k)
    limit=(datetime.fromisoformat(site.now)+timedelta(days=14)).isoformat(timespec='minutes')
    rows=[]
    for uid,g in data.get('games',{}).items():
        stamp,label,a,b,d,total=g
        if stamp>site.now:continue
        key=data.get('tournaments',{}).get(uid)
        rows.append((stamp,label,competition(k,key,label),a,b,d,total))
    for key,group in data.get('fixtures',{}).items():
        for stamp,label,a,b in group:
            if site.now<stamp<=limit and a!=b:
                rows.append((stamp,label,competition(k,key,label),a,b,None,None))
    return sorted(rows,key=lambda g:g[0]),data.get('checks',{})

def render(site):
    collection={k:gather(site,k) for k in site.sports}
    for i in (0,1):language(site,collection,i)

def language(site,collection,i):
    def t(a,b):return b if i else a
    lang=t('en','es')
    hub=t('Sports seasons & tournaments','Temporadas y torneos deportivos')
    names=site.sports.copy()
    if i:names.update(ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario',soccer='Fútbol',tennis='Tenis')
    src=Path(t('nba.html','futbol-xg.html')).read_text()
    head=site.absolute(src[src.index('<body>'):src.index('<main>')])
    if not i:head=site.nav(head)
    foot=site.absolute(src[src.index('<footer>'):])
    def save(k,title,desc,body,items):
        url=site.base+path(i,k)
        site.urls.add(url)
        trail=[('Winning4U','/'),(hub,path(i))]+([(title,path(i,k))] if k else [])
        def listing(entries):return [{'@type':'ListItem','position':n,'name':label,'item':site.base+dest} for n,(label,dest) in enumerate(entries,1)]
        schema={'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','url':url,'name':title,'description':desc,'inLanguage':lang,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'},'mainEntity':{'@type':'ItemList','itemListElement':listing(items)}},{'@type':'BreadcrumbList','itemListElement':listing(trail)}]}
        alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+path(j,k)}">' for j,l in [(0,'en'),(1,'es'),(0,'x-default')])
        file=site.out/path(i,k)[1:]
        file.parent.mkdir(exist_ok=True)
        file.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(title)} | Winning4U Picks</title>
<meta name="description" content="{h(desc)}"><link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{CSS}</style><script type="application/ld+json">{json.dumps(schema)}</script><script defer src="/analytics.js"></script></head>
{head}<main id="season"><div class="links"><a href="{path(i)}">{hub}</a><a id="slang" href="{path(1-i,k)}">{t('Español','English')} ↗</a></div>
<h1>{h(title)}</h1><p>{h(desc)}</p>{body}<aside><b>{t('Coverage','Cobertura')}</b><p>{t('Source: The Odds API. Updates rotate across leagues. Gaps are possible. The next 14 days are measured from the build time below. Times use scheduled starts in UTC. Verify changes with the competition organizer.','Fuente: The Odds API. Las actualizaciones rotan entre ligas y puede haber lagunas. Los próximos 14 días se cuentan desde la fecha de generación indicada abajo. Las horas de inicio se expresan en UTC. Confirma cambios con el organizador.')}</p>
<small>{t('Built','Generado')} · {site.now.replace('T',' ')} UTC</small></aside></main><script>{JS}</script>{foot}''',encoding='utf8')
    cards=[];items=[]
    for k,name in names.items():
        rows,checks=collection[k]
        title,question,answer,sources=GUIDES[k]
        sportTitle=title[i]
        labels=list(dict.fromkeys(site.leagues[k].values()))
        n=sum(r[5] is not None for r in rows)
        future=len(rows)-n
        summary=t(f'{n} recorded finals · {future} scheduled starts',f'{n} resultados · {future} citas previstas')
        nextgame=next((r for r in rows if r[5] is None),None)
        extra='' if nextgame is None else f'<p>{nextgame[0].replace("T"," ")} UTC<br>{h(nextgame[4])} vs {h(nextgame[3])}</p>'
        cards.append(f'<a class="sport" href="{path(i,k)}"><small>{h(name)}</small><h2>{h(sportTitle)} ↗</h2><b>{summary}</b>{extra}</a>')
        items.append((sportTitle,path(i,k)))
        intro=t(f'Explore {name} results and scheduled games by competition. Use the guide to interpret {sportTitle} records.',f'Consulta los resultados y el calendario de {name} por competición. La guía explica cómo interpretar los datos de {sportTitle}.')
        body='<div class="links">'+site.link(trends.route(k,i),t('Historical trends','Tendencias'))+site.link(power.route(k,i),t('Power rankings','Clasificaciones'))+site.link(t('/previews.html#','/previas.html#')+k,t('Previews','Previas'))+'</div>'
        body+=f'<aside id="guide"><small>{t("Tournament guide","Guía del torneo")}</small><h2>{h(question[i])}</h2><p>{h(answer[i])}</p><p>{t("Official sources","Fuentes oficiales")} · '+ ' · '.join(site.link(u,l+' ↗') for l,u in sources)+'</p></aside>'
        body+='<h2 id="schedule">'+t('Season explorer','Explorar la temporada')+'</h2><p>'+summary+'</p>'
        body+='<p>'+t('Results can include regular season and postseason games. A date alone cannot establish a playoff round or qualification. Reporting windows run July to June, except MLB, WNBA and tennis, which use calendar years.','Los resultados pueden incluir temporada regular y eliminatorias. La fecha por sí sola no confirma una ronda ni la clasificación. Los períodos van de julio a junio, salvo MLB, WNBA y tenis, que usan años naturales.')+'</p>'
        parts=[(question[i],path(i,k)+'#guide'),(t('Season explorer','Explorar la temporada'),path(i,k)+'#schedule')]
        games=defaultdict(list)
        participants=defaultdict(set)
        for r in rows:
            games[r[2],trends.season(r[1],r[0])].append(r)
            if r[5] is not None:participants[r[1]].update(r[3:5])
        if rows:
            def select(key,caption,choices):
                return f'<label>{caption}<select id="{key}"><option value="">{t("All","Todos")}</option>'+''.join(f'<option value="{h(a)}">{h(b)}</option>' for a,b in choices)+'</select></label>'
            windows=sorted({w for l,w in games},reverse=True)
            comps=sorted({l for l,w in games})
            body+='<div id="filters" hidden>'+select('comp',t('Competition','Competición'),[(l,l) for l in comps])+select('windowKey',t('Period','Período'),[(w,w) for w in windows])+select('kind',t('Status','Estado'),[('up',t('Next 14 days','Próximos 14 días')),('done',t('Final scores','Resultados finales'))])+f'<label>{t("Team or player","Equipo o tenista")}<input type="search" id="findTeam"></label><button id="clean">{t("Clear","Borrar")}</button><output id="number" aria-live="polite"></output></div>'
        else:body+='<p>'+t('No saved results or upcoming starts in this window. Check the official source above for the current schedule.','Sin resultados guardados ni próximos partidos en este período. Consulta el calendario oficial en el enlace anterior.')+'</p>'
        for j,((l,w),rs) in enumerate(sorted(games.items(),key=lambda p:p[1][-1][0],reverse=True)):
            group='period-'+site.slug(l+' '+w)
            parts.append((l+' · '+w,path(i,k)+'#'+group))
            body+=f'<section class="group" id="{group}" data-league="{h(l)}" data-period="{w}"><h2>{h(l)} · {w}</h2>'
            for mode in ['up','done']:
                entries=[r for r in rs if (r[5] is None)==(mode=='up')]
                if not entries:continue
                heading=t('Next 14 days','Próximos 14 días') if mode=='up' else t('Final scores','Resultados finales')
                if mode=='done':entries.reverse()
                body+=f'<details data-kind="{mode}"'+(' open' if mode=='up' or len(entries)<=6 else '')+f'><summary>{heading} · <span>{len(entries)}</span></summary>'
                for stamp,label,_,a,b,d,total in entries:
                    if d is None:score=t('Scheduled','Programado')
                    elif k=='tennis':score=t('Winner: ','Ganador: ')+h(a if d>0 else b)
                    else:score=f'{(total-d)//2} – {(total+d)//2}'
                    opponent=h(b)+' vs '+h(a)
                    if a in participants[label] and b in participants[label]:
                        params=urlencode(dict(sport=k,league=label,a=b,b=a,n=5))
                        opponent=f'<a href="{t("/analyzer.html","/comparador.html")}#{h(params)}">{opponent} ↗</a>'
                    body+=f'<div class="fixture"><time datetime="{stamp}:00Z">{stamp.replace("T"," ")} UTC</time><span>{opponent}</span><b>{score}</b></div>'
                body+='</details>'
            body+='</section>'
        body+='<h2>'+t('Competition coverage','Cobertura por competición')+'</h2>'
        for key,label in site.leagues[k].items():
            checked=checks.get(key,'')[:16].replace('T',' ')
            body+='<div class="check"><b>'+h(competition(k,key,label))+'</b><span>'+(t('Checked ','Consulta ')+checked+' UTC' if checked else t('No saved check','Sin consulta guardada'))+'</span></div>'
        body+='<div class="links">'+site.link(path(i),t('All sports','Todos los deportes'))+site.link('#guide',t('Back to guide','Volver a la guía'))+'</div>'
        save(k,sportTitle,intro,body,parts)
    save('',hub,t('Browse eight sports, compare past results and check upcoming games. Each guide links to official competition resources and the research archive.','Explora ocho deportes, compara resultados y consulta próximos partidos. Cada guía enlaza a fuentes oficiales y al archivo de análisis.'),'<div class="cards">'+''.join(cards)+'</div>',items)

CSS="""
#season{max-width:1080px;padding:22px 0 48px;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}#season [hidden]{display:none!important}
#season h1{font-size:clamp(42px,7vw,78px);line-height:1}#season h2{font-size:clamp(28px,4vw,36px);line-height:1.05;margin:16px 0}
#season p{max-width:78ch;color:#c7d4da;line-height:1.65}#season a,#season summary{color:var(--lime)}#season a:hover{text-decoration:underline}
#season .links,#season .check,#filters{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px 22px;margin:24px 0}
#season .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(410px,100%),1fr));gap:16px}
#season .sport,#season aside{display:block;color:white;background:#152126;border:1px solid #39494f;border-radius:16px;padding:clamp(16px,3vw,28px)}
#season .sport:hover{border-color:var(--lime)}#season aside{margin:30px 0;border-left:4px solid var(--lime)}
#filters label{flex:1 1 160px;min-width:0;font-size:14px}#filters input,#filters select{background:#111c22;color:white;height:46px;border:1px solid #526268}
#filters button{background:var(--lime);font-weight:bold;color:#0b1013}#filters output{margin:0}
#season summary{cursor:pointer;padding:14px 0;font-weight:bold}#season .fixture{display:grid;grid-template-columns:190px 1fr minmax(100px,auto);gap:12px;align-items:center;padding:14px 8px;border-top:1px solid #34434a}
#season .fixture time,#season .check span{color:#bacbd1;font-size:14px}#season .check{margin:8px 0}#season section{padding:12px 0}
@media(max-width:680px){#season .fixture{grid-template-columns:minmax(0,1fr) auto}#season time{grid-column:1/-1}#season .fixture b{max-width:110px}}
"""
JS=r"""
(()=>{
 const $=id=>document.getElementById(id),box=$('filters');
 function switchLink(){
   const link=$('slang'),params=new URLSearchParams();
   if(box)for(const id of ['comp','windowKey','kind','findTeam'])if($(id).value)params.set(id,$(id).value);
   const hash=params.toString()||(location.hash.includes('=')?'':location.hash.slice(1));
   link.setAttribute('href',link.getAttribute('href').split('#')[0]+(hash?'#'+hash:''));
 }
 if(!box){switchLink();return}
 const controls=['comp','windowKey','kind','findTeam'];
 const sections=[...document.querySelectorAll('#season .group')];
 const fold=x=>x.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
 const labels=new Map([...document.querySelectorAll('.fixture')].map(r=>[r,fold(r.querySelector('span').textContent)]));
 function update(){
   let count=0;
   const term=fold($('findTeam').value);
   for(const section of sections){
     let visible=0;
     const allowed=(!$('comp').value||$('comp').value===section.dataset.league)&&(!$('windowKey').value||$('windowKey').value===section.dataset.period);
     for(const block of section.querySelectorAll('details')){
       let n=0;
       for(const row of block.querySelectorAll('.fixture')){
         row.hidden=!allowed||!!($('kind').value&&$('kind').value!==block.dataset.kind)||!labels.get(row).includes(term);
         if(!row.hidden)n++;
       }
       block.hidden=!n;
       block.querySelector('summary span').textContent=n;
       block.open=!!(term||$('kind').value||block.dataset.kind==='up'||n<=6);
       visible+=n;
     }
     section.hidden=!visible;count+=visible;
   }
   $('number').textContent=count?count+' / '+labels.size:(document.documentElement.lang==='es'?'Sin resultados':'No matches');
   switchLink();
 }
 const initial=new URLSearchParams(location.hash.slice(1));
 for(const id of controls){$(id).value=initial.get(id)||'';$(id).oninput=update}
 $('clean').onclick=()=>{for(const id of controls)$(id).value='';history.replaceState(null,'',location.pathname);update()};
 box.hidden=false;update();
})();
"""
