"""Pre-render independent rankings from collected finals. No network access."""
from collections import defaultdict
from datetime import date,timedelta
from html import escape as e
from statistics import mean
from pathlib import Path
import json
import trends

def route(k='',es=False):
    return ('/clasificaciones' if es else '/power-rankings')+('-'+k if k else '')+'.html'

def ranks(entries,field,low=False):
    order=sorted((n for n in entries if entries[n].get(field) is not None),
                 key=lambda n:((1 if low else -1)*entries[n][field],n))
    last=None
    result={}
    for i,n in enumerate(order,1):
        v=entries[n][field]
        if v!=last:position=i
        last=v
        result[n]=position
    return result

def calculate(rows,day,tennis=False):
    """Use the 90 completed UTC start dates ending on day, newest first."""
    history=defaultdict(list)
    cutoff=(day-timedelta(days=89)).isoformat()
    for stamp,league,a,b,m,total in sorted(rows,reverse=True):
        if not cutoff<=stamp[:10]<=day.isoformat():continue
        for n,opp,d,h in [(a,b,m,True),(b,a,-m,False)]:
            history[n].append((opp,1 if d>0 else 0 if d<0 else .5,h,(total+d)/2,(total-d)/2))
    def adjusted(games):
        return (1+sum(g[1] for g in games))/(len(games)+2)
    def rate(games):
        return round(100*mean(g[1] for g in games),2) if len(games)>=2 else None
    rated={}
    for n,h in history.items():
        sample=h[:10]
        if len(sample)<2:continue
        other={opp:[g for g in history[opp] if g[0]!=n][:10] for opp in {g[0] for g in sample}}
        strength=mean(adjusted(other[g[0]]) for g in sample)
        values=[g[1] for g in sample]
        item={'games':len(sample),'power':round(80*adjusted(sample)+20*strength,2),
              'form':rate(sample[:5]),'sos':round(100*strength,2) if any(other.values()) else None,
              'evidence':sum(bool(other[g[0]]) for g in sample),
              'record':'–'.join(str(values.count(i)) for i in (1,0,.5))}
        if not tennis:
            item.update(attack=round(mean(g[3] for g in sample),2),defense=round(mean(g[4] for g in sample),2),
                        home=rate([g for g in sample if g[2]]),away=rate([g for g in sample if not g[2]]))
        rated[n]=item
    return rated,history

def groups(rows,day,tennis):
    latest,hist=calculate(rows,day,tennis)
    old,_=calculate(rows,day-timedelta(days=7),tennis)
    full={n:r for n,r in latest.items() if r['games']>=5}
    previous={n:r for n,r in old.items() if r['games']>=5}
    then=ranks(previous,'power')
    for name,pos in ranks(full,'power').items():
        if len(full)>1 and len(then)>1 and name in then:
            full[name]['change']=then[name]-pos
    return full,{n:r for n,r in latest.items() if r['games']<5},hist

def render(site,es):
    t=lambda a,b:b if es else a
    link=site.link
    lang=t('en','es')
    day=date.fromisoformat(site.now[:10])
    since=(day-timedelta(days=89)).isoformat()
    names=site.sports.copy()
    if es:names.update(ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario',soccer='Fútbol',tennis='Tenis')
    title=t('Sports power rankings','Clasificaciones deportivas')
    root=route('',es)
    src=Path('futbol-xg.html' if es else 'nba.html').read_text()
    hdr=site.absolute(src[src.index('<body>'):src.index('<main>')])
    hdr=hdr.replace('<nav>','<nav><a href="/diario.html">Análisis diario</a><a href="/tendencias.html">Tendencias</a><a href="/clasificaciones.html">Clasificaciones</a>') if es else site.nav(hdr)
    foot=site.absolute(src[src.index('<footer>'):])
    def save(k,heading,desc,body,items,index):
        path=route(k,es);url=site.base+path
        if index:site.urls.add(url)
        alt=''.join(f'<link rel="alternate" hreflang="{c}" href="{site.base+route(k,c=="es")}">' for c in ['en','es','x-default'])
        crumbs=[('/',t('Home','Inicio'))]+([(root,title)] if k else [])
        graph=[{'@type':'CollectionPage','url':url,'name':heading,'description':desc,'inLanguage':lang,
                'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'},
                'mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i,'name':n,'url':site.base+p} for i,(p,n) in enumerate(items,1)]}},
               {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':n,'item':site.base+p} for i,(p,n) in enumerate(crumbs+[(path,heading)],1)]}]
        structured=json.dumps({'@context':'https://schema.org','@graph':graph}).replace('<',r'\u003c')
        robots='' if index else '<meta name="robots" content="noindex,follow">'
        trail=' / '.join(link(p,n) for p,n in crumbs)
        switch=link(route(k,not es),t('Español','English'))
        (site.out/path[1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(heading)} | Winning4U Picks</title><meta name="description" content="{e(desc)}">{robots}
<link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{e(heading)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/archive.css"><link rel="stylesheet" href="/power.css"><style>{site.consent}</style>
<script type="application/ld+json">{structured}</script><script defer src="/analytics.js"></script><script defer src="/power.js"></script></head>
{hdr}<main id="power"><div class="pnav"><div>{trail}</div>{switch}</div>
<small>Winning4U / {since} – {day.isoformat()} UTC</small><h1>{e(heading)}</h1><p class="lead">{e(desc)}</p>{body}{method}</main>{foot}''',encoding='utf8')
    method='<section id="formula"><h2>'+t('How the ratings work','Cómo se calcula')+'</h2>'
    notes=[
    ('We rank within each competition using up to ten collected finals per participant in 90 UTC dates. Five or more results qualify for the main table. Two to four appear separately. One result is insufficient. A table needs two participants.',
     'Cada competición usa hasta diez resultados por participante en 90 fechas UTC. Con cinco o más se entra en la tabla principal. Con dos a cuatro se aparece en la provisional. Uno no basta. Cada tabla requiere dos participantes.'),
    ('Power = 80% adjusted record + 20% opponent strength. Each win earns one, a tie earns half and a loss earns zero. Add one point and two games before dividing to temper small samples. A 3–1–1 record becomes 4.5 ÷ 7. Against average opposition (50), that gives 61.43 out of 100. This score is not a win probability.',
     'Puntuación = 80 % de balance ajustado y 20 % de dificultad. Una victoria vale uno, un empate medio y una derrota cero. Se suman un punto y dos partidos antes de dividir para moderar muestras pequeñas. Con 3–1–1 se obtiene 4,5 ÷ 7. Ante rivales de nivel 50, el índice es 61,43 sobre 100. No es una probabilidad de victoria.'),
    ('Opponent strength averages those same adjusted rates for opponents, once per meeting, excluding games against the rated participant. Each opponent uses up to ten other finals in the window. Missing records contribute 50. A dash indicates no independent evidence. Coverage counts games with opponent evidence.',
     'La dificultad promedia el balance ajustado de los rivales por encuentro, excluyendo los enfrentamientos con el participante evaluado. Se usan hasta diez partidos adicionales del rival en el período. Sin datos se asigna 50. Una raya indica que faltan datos independientes. La cobertura cuenta partidos con datos de rivales.'),
    ('Form uses up to five games. Form and listed home/away rates give half credit for ties, without adjustment. Each split needs two appearances. Offense and defense use average scoring and concessions per game. Lower is better on defense. Listed sides can include neutral venues. Tennis uses match results only.',
     'La forma incluye hasta cinco partidos. La forma y los porcentajes como local o visitante dan medio punto por empate sin ajuste. Cada grupo requiere dos partidos. Ataque y defensa son medias a favor y en contra. En defensa se prefiere la cifra menor. Puede haber sedes neutrales. En tenis solo cuentan los resultados.'),
    ('Weekly change compares the main rank with a reconstruction ending seven UTC dates earlier. Positive means up. Eligibility changes can move a ranking. Equal values at two decimals share rank. Missing results, schedule gaps and different season dates limit comparisons. These are independent ratings, not official standings or paid selections.',
     'El cambio semanal compara la posición principal con la reconstruida siete fechas UTC antes. Un valor positivo indica ascenso. La entrada y salida de participantes afecta la posición. Los valores iguales a dos decimales comparten puesto. Puede faltar información y se pueden mezclar temporadas. No son clasificaciones oficiales ni selecciones de pago.')]
    method+=''.join('<p>'+t(a,b)+'</p>' for a,b in notes)+'<p class="sources">'+t('Results','Resultados')+' · <a href="https://the-odds-api.com/">The Odds API</a> · Winning4U Picks</p></section>'
    def show(x):
        return '—' if x is None else f'{x:.2f}'.replace('.',t('.',','))
    def board(entries,provisional,tennis,label,k):
        heading=t('Provisional · 2–4 finals','Provisional · 2–4 resultados') if provisional else t('Main rankings · 5–10 finals','Tabla principal · 5–10 resultados')
        cols={'power':t('Power','Índice'),'form':t('Form %','Forma %'),'sos':t('Schedule','Dificultad')}
        if not tennis:cols.update(attack=t('Offense','Ataque'),defense=t('Defense ↓','Defensa ↓'),home=t('Home %','Local %'),away=t('Away %','Visitante %'))
        if not provisional:cols['change']=t('7-day move','Cambio 7 días')
        positions={field:ranks(entries,field,field=='defense') for field in cols}
        text='<div class="board"><h3>'+heading+'</h3>'
        if not provisional:
            for positive in (True,False):
                movers=[(v['change'],n) for n,v in entries.items() if v.get('change',0)*(1 if positive else -1)>0]
                if movers:
                    best=(max if positive else min)(m for m,n in movers)
                    leaders=sorted(n for m,n in movers if m==best)
                    tag=t('Biggest rise','Mayor subida') if positive else t('Biggest fall','Mayor bajada')
                    text+=f'<p>{tag} ({best:+d}) · '+', '.join(e(n) for n in leaders)+'</p>'
        text+='<div class="filters" hidden><label>'+t('Rank by','Ordenar por')+'<select>'+''.join(f'<option value="{field}">{name}</option>' for field,name in cols.items())+'</select></label><label>'+t('Find','Buscar')+'<input type="search" placeholder="'+e(label)+'"></label><output aria-live="polite"></output></div>'
        text+='<p class="hint">'+t('Scroll table for more stats →','Desliza la tabla para ver más →')+'</p>'
        text+='<div class="scroll" tabindex="0"><table><caption>'+e(label)+' · '+t('Wins–losses–ties','Victorias–derrotas–empates')+'</caption><thead><tr><th>#</th><th>'+t('Name','Nombre')+'</th><th>'+t('Record','Balance')+'</th>'+''.join(f'<th data-field="{f}">{desc}</th>' for f,desc in cols.items())+'<th>'+t('Coverage','Cobertura')+'</th></tr></thead><tbody>'
        for n,pos in positions['power'].items():
            d=entries[n]
            href=trends.route(k,es)+'#'+trends.anchor(label,n)
            text+=f'<tr><td>{pos}</td><th scope="row">'+link(href,n)+'</th><td>'+d['record']+'</td>'
            for f in cols:
                val=d.get(f)
                printed=f'{val:+d}' if f=='change' and val is not None else show(val)
                rank=positions[f].get(n,'')
                text+=f'<td data-field="{f}" data-rank="{rank}">{printed}</td>'
            text+=f'<td>{d["evidence"]}/{d["games"]}</td></tr>'
        return text+'</tbody></table></div></div>'
    cards=[];links=[];overall=[0,0];highlights=[]
    for k,name in names.items():
        data=site.load(k);allrows=list(data.get('games',{}).values())
        path=route(k,es);links.append((path,name))
        heading=t(name+' power rankings','Clasificación de '+name)
        desc=t('Compare player form and opponent strength across covered ATP and WTA matches.','Compara la forma y la dificultad de los rivales en partidos de ATP y WTA con cobertura.') if k=='tennis' else t(f'Compare {name} results, opponent strength, recent form, offense and defense. Each table uses only collected finals.',f'Compara resultados de {name}, dificultad, forma reciente, ataque y defensa. Las tablas usan solo resultados registrados.')
        panels=[];items=[];main_count=early_count=0;index=False
        for i,l in enumerate(dict.fromkeys(site.leagues[k].values())):
            rows=[g for g in allrows if g[1]==l]
            full,early,hist=groups(rows,day,k=='tennis')
            main_count+=len(full);early_count+=len(early)
            index=index or len(full)>=4
            items.append((path+'#group-'+str(i),l))
            checks=[v for key,v in data.get('checks',{}).items() if site.leagues[k].get(key)==l]
            sub=t('Last check','Última consulta')+' · '+max(checks)[:16].replace('T',' ')+' UTC' if checks else t('Awaiting coverage','Sin datos aún')
            area=f'<section id="group-{i}"><small>{sub}</small><h2>{e(l)}</h2>'
            single=len(hist)-len(full)-len(early)
            area+='<div class="counts">'+''.join(f'<span><b>{v}</b>{desc}</span>' for v,desc in [(len(full),t('5+ games','5+ partidos')),(len(early),t('2–4 games','2–4 partidos')),(single,t('1 game','1 partido'))])+'</div>'
            if len(full)>=2:
                top=max(v['power'] for v in full.values())
                leaders=sorted(n for n,v in full.items() if v['power']==top)
                lead=', '.join(leaders[:3])+(' +' + str(len(leaders)-3) if len(leaders)>3 else '')
                highlights.append(site.tile(path+'#group-'+str(i),l,lead,t('Power','Índice')+' · '+show(top)))
            if len(full)<2:area+='<p>'+t('Main rankings need two participants with at least five results each.','La tabla principal requiere dos participantes con al menos cinco resultados cada uno.')+'</p>'
            else:area+=board(full,False,k=='tennis',l,k)
            if len(early)>=2:
                area+='<p>'+t('Small sample. These preliminary scores can change sharply after one game.','Muestra pequeña. Un solo partido puede cambiar mucho estas puntuaciones.')+'</p>'+board(early,True,k=='tennis',l,k)
            panels.append(area+'</section>')
        body='<div class="buttons">'+link('#formula',t('Rating method','Cómo se calcula'))+link(trends.route(k,es),t('Explore splits','Estadísticas'))+link(('/diario.html#' if es else '/daily.html#')+k,t('Daily results','Resultados diarios'))+'</div>'
        if len(items)>1:body+='<div class="buttons">'+''.join(link(*entry) for entry in items)+'</div>'
        save(k,heading,desc,body+''.join(panels),items,index)
        cards.append(site.tile(path,t('Power rankings','Clasificación'),name,t(f'{main_count} with 5+ games · {early_count} with 2–4',f'{main_count} con 5+ partidos · {early_count} con 2–4')))
        overall[0]+=main_count;overall[1]+=early_count
    desc=t('Compare results and strength of schedule within each competition. Early scores are kept separate until five games are available.','Compara resultados y dificultad dentro de cada competición. Las puntuaciones provisionales se separan hasta reunir cinco partidos.')
    summary=t(f'{overall[0]} participants have five or more results. {overall[1]} have two to four.',f'{overall[0]} participantes tienen cinco o más resultados. {overall[1]} tienen de dos a cuatro.')
    overview=('<h2>'+t('Main table leaders','Líderes de las tablas principales')+'</h2><div class="grid">'+''.join(highlights)+'</div>') if highlights else ''
    save('',title,desc,overview+'<p>'+summary+'</p><div class="buttons">'+link('#formula',t('How the ratings work','Cómo se calcula'))+'</div><div class="grid">'+''.join(cards)+'</div>',links,True)
