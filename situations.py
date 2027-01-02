"""Generate both languages from the same saved game and price observations."""
import json,datetime as dt
from collections import defaultdict
from html import escape as h
from pathlib import Path
import trends,history,board

def splits(games,ten):
    out=defaultdict(list)
    for i,g in enumerate(games):
        out['all'].append(g)
        if not ten:
            out['home' if g[2] else 'away'].append(g)
            spread=history.line(g,'spreads')
            if spread and spread[0]:out['fav' if spread[0]<0 else 'dog'].append(g)
            if history.line(g,'totals'):out['total'].append(g)
        if not i:continue
        prev=games[i-1]
        if g[0]==prev[0]:continue
        gap=g[3]
        if gap<=14:
            out[['same','next','one'][gap] if gap<3 else 'long'].append(g)
        sign=history.sign(prev[1])
        out[{1:'win',-1:'loss',0:'draw'}[sign]].append(g)
        if i>=2 and history.sign(games[i-2][1])==sign and sign:
            out['wins' if sign>0 else 'losses'].append(g)
    return out

CSS="""
nav{flex-wrap:wrap}
#st{max-width:1140px;margin:auto;padding:28px 4%;overflow-wrap:anywhere}
#st h1{font-size:clamp(34px,5vw,66px);line-height:1.03;letter-spacing:-.045em;margin:26px 0}
#st p,#st small{color:#bfcedb;line-height:1.6}
#st a,#st summary,#st strong{color:var(--lime,#caff53)}
#st .bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:18px 0}
#st select,#st input,#st aside,#st details{background:#142132;border:1px solid #34465b;border-radius:14px;padding:14px;color:white;min-width:0;max-width:100%;box-sizing:border-box}
#st select,#st input{flex:1 1 175px;font-size:16px}
#st details{margin:12px 0}
#st summary{cursor:pointer;font-weight:700}
#st .scroll{overflow:auto;margin-top:12px}
#st table{width:100%;border-collapse:collapse;font-size:15px;font-variant-numeric:tabular-nums}
#st th,#st td{text-align:right;white-space:nowrap;border-top:1px solid #334356;padding:12px 9px}
#st th:first-child{text-align:left;white-space:normal;min-width:120px;max-width:280px}
#st thead{color:#b6c8d9}
#st tr:hover{background:#203348}
#st [hidden]{display:none}
#st h2{font-size:24px;margin:30px 0 10px}
"""
JS="""
(()=>{
const root=document.querySelector('#st'),fields=[...root.querySelectorAll('select,input')];
const norm=x=>x.trim().toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
function apply(){
 const [sport,cond,min,q]=fields.map(f=>f.value);
 let total=0;
 for(const group of root.querySelectorAll('section')){
 let shown=0;
 for(const block of group.querySelectorAll('details')){
 let count=0;
 for(const row of block.querySelectorAll('tbody tr')){
 const yes=(!sport||group.id===sport)&&row.dataset.c===cond&&+row.dataset.n>=+min&&norm(row.cells[0].textContent).includes(norm(q));
 row.hidden=!yes;if(yes)count++;
 }
 block.hidden=!count;block.open=!!count&&!!(sport||q||cond!=='all'||min!=='1');
 block.querySelector('b').textContent=count;shown+=count;
 }
 group.hidden=(!shown&&!!group.querySelector('details'))||!!(sport&&group.id!==sport);
 total+=shown;
 }
 root.querySelector('output').textContent=total;
 root.querySelector('#none').hidden=!!total;
}
fields.forEach(f=>f.addEventListener('input',apply));
root.querySelector('button').onclick=()=>{fields.forEach(f=>f.tagName==='SELECT'?f.selectedIndex=0:f.value='');apply()};
apply();
})();
"""
def render(s):
    state=board.read()
    history.capture(state,dt.datetime.fromisoformat(s.now))
    data={}
    for k in s.sports:
        raw=s.load(k).get('games',{})
        lines=history.matched(raw,state.get('reference',{}),k,s.leagues[k])
        groups=defaultdict(list)
        for g in raw.values():groups[g[1],trends.season(g[1],g[0])].append(g)
        data[k]=[(l,season,len(rows),trends.collect(rows,lines)) for (l,season),rows in sorted(groups.items(),reverse=True)]
    for es in (False,True):
        def t(a,b):return b if es else a
        lang=t('en','es')
        paths=['/situational-trends.html','/situaciones.html']
        url=s.base+paths[es]
        names=s.sports.copy()
        if es:names.update(ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario',soccer='Fútbol',tennis='Tenis')
        conditions=dict(all=t('All results','Todos los resultados'),home=t('Home','Local'),away=t('Away','Visitante'),win=t('After a win','Tras una victoria'),loss=t('After a loss','Tras una derrota'),draw=t('After a draw','Tras un empate'),wins=t('After 2+ wins','Tras 2 o más victorias'),losses=t('After 2+ losses','Tras 2 o más derrotas'),same=t('Same UTC day','Mismo día UTC'),next=t('Back-to-back dates','Días consecutivos'),one=t('1 day between','1 día intermedio'),long=t('2–13 days between','2–13 días intermedios'),fav=t('Spread favorite','Favorito por hándicap'),dog=t('Spread underdog','No favorito por hándicap'),total=t('With a total line','Con línea de total'))
        def select(label,choices):
            return f'<select aria-label="{label}">'+''.join(f'<option value="{v}">{h(name)}</option>' for v,name in choices.items())+'</select>'
        title=t('Situational betting trends by sport','Tendencias de apuestas por situación y deporte')
        desc=t('Compare team records at home, away, on consecutive dates and after winning or losing streaks. Check spread and total results where pregame lines are available.','Compara resultados como local y visitante, en días consecutivos y tras rachas de victorias o derrotas. Consulta hándicaps y totales con líneas previas disponibles.')
        sections=[];total=0;finals=0
        for k,name in names.items():
            ten=k=='tennis'
            blocks=[]
            for l,season,n,teams in data[k]:
                finals+=n;total+=len(teams)
                labels=[t('Player','Tenista') if ten else t('Team','Equipo'),t('Situation','Situación'),'N',t('W–L–D','V–D–E'),t('Latest run¹','Racha¹')]
                if not ten:labels+=['ATS',t('Over–Under–Push','Más–Menos–Igual')]
                rows=[]
                for a,games in sorted(teams.items()):
                    dest=s.path('perfiles',l,a) if es else s.team(l,a)
                    result,count=history.streak(games)
                    run={1:t('W','V'),-1:t('L','D'),0:t('D','E')}[result]+str(count)
                    for key,subset in splits(games,ten).items():
                        values=[conditions[key],str(len(subset)),trends.record(subset),run]
                        if not ten:values+=history.grades(subset)
                        rows.append(f'<tr data-c="{key}" data-n="{len(subset)}"><th scope="row">{s.link(dest,a)}</th>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
                blocks.append(f'<details><summary>{h(l)} · {season} · <b>{len(teams)}</b> '+t('profiles','perfiles')+f'</summary><div class="scroll" tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+v+'</th>' for v in labels)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div></details>')
            sections.append(f'<section id="{k}"><h2>{h(name)}</h2>'+(''.join(blocks) or '<p>'+t('Awaiting archived results.','A la espera de resultados.')+'</p>')+s.link(trends.route(k,es),t('Explore statistics','Ver estadísticas')+' →')+'</section>')
        filters=select(t('Sport','Deporte'),{'':t('All sports','Todos los deportes'),**names})+select(t('Situation','Situación'),conditions)+select(t('Minimum sample','Muestra mínima'),{str(n):str(n)+t('+ results','+ resultados') for n in (1,2,5,10,20)})
        prompt=t('Team or player','Equipo o tenista')
        info=t('N counts qualifying results. W–L–D means wins, losses and draws. ¹The latest run uses all recorded results in that season, regardless of filter. After two wins counts the following game, so a third win qualifies and a loss also qualifies.','N cuenta los partidos que cumplen el filtro. V–D–E indica victorias, derrotas y empates. ¹La racha más reciente usa toda la temporada registrada, independientemente del filtro. Tras dos victorias se cuenta el siguiente partido, tanto si se gana como si se pierde.')
        rest=t('Date gaps use scheduled starts in UTC. A Monday start followed by Wednesday has one intervening day. Missing games can distort rest and streaks. Listed home teams may play at neutral sites. Tennis uses results and dates only.','Los intervalos usan las fechas de inicio en UTC. Entre lunes y miércoles hay un día intermedio. Los partidos ausentes pueden alterar descansos y rachas. El local puede jugar en sede neutral. En tenis solo se usan resultados y fechas.')
        odds=t('Negative spreads identify favorites and positive spreads identify underdogs. Zero is excluded from both. ATS counts covers, misses and pushes. Totals count overs, unders and pushes. Each market uses its own matched sample, which may be smaller than N. A dash means no matched line.','El hándicap negativo identifica al favorito y el positivo al no favorito. El cero se excluye de ambos. ATS indica hándicaps cubiertos, fallados e igualados. Los totales cuentan resultados por encima, por debajo e iguales a la línea. Cada mercado usa su propia muestra, que puede ser menor que N. Una raya indica que falta la línea.')
        source=t('The Odds API · Rotating archive. Final scores are compared with the last recorded pregame DraftKings whole or half line for the same event, teams and start time. Official settlement may differ. Seasons run July–June except MLB, WNBA and tennis, which use calendar years.','The Odds API · Archivo rotativo. Se compara el marcador final con la última línea entera o de medio punto registrada en DraftKings antes del inicio para el mismo evento, equipos y horario. La liquidación oficial puede variar. Las temporadas van de julio a junio salvo MLB, WNBA y tenis, que usan años naturales.')
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        head=s.absolute(src[src.index('<body>'):src.index('<main>')])
        if not es:head=s.nav(head)
        foot=s.absolute(src[src.index('<footer>'):])
        schema={'@context':'https://schema.org','@type':'CollectionPage','name':title,'url':url,'description':desc,'inLanguage':lang,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':s.base+'/'},'mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','name':name,'position':j,'url':url+'#'+k} for j,(k,name) in enumerate(names.items(),1)]}}
        alt=''.join(f'<link rel="alternate" hreflang="{code}" href="{s.base+paths[j]}">' for code,j in [('en',0),('es',1),('x-default',0)])
        (s.out/paths[es][1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | Winning4U Picks</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><link rel="stylesheet" href="/assets/site.css"><style>{s.consent}{CSS}</style><script type="application/ld+json">{json.dumps(schema)}</script><script defer src="/analytics.js"></script></head>
{head}<main id="st"><div class="bar">{s.link(t('/teams.html','/equipos.html'),t('Team research','Análisis de equipos'))}{s.link(paths[not es],t('Español','English'))}</div>
<h1>{title}</h1><p>{desc}</p><strong>{finals} {t('archived finals','resultados registrados')}</strong> · {s.now.replace('T',' ')} UTC
<div class="bar">{filters}<input type="search" aria-label="{prompt}" placeholder="{prompt}"><button class="btn" type="button">{t('Reset','Restablecer')}</button></div>
<b>{t('Matching profiles by season','Perfiles por temporada')} · <output aria-live="polite">{total}</output></b>
<p hidden id="none">{t('No matching results. Try a smaller sample or another situation.','Sin resultados. Prueba una muestra menor u otra situación.')}</p>
<p>{info}</p><small>{t('Swipe tables sideways for market records. A dash means no matched line.','Desliza las tablas para ver los mercados. Una raya indica que falta la línea.')}</small>
{''.join(sections)}<aside><h2>{t('How are these records calculated?','¿Cómo se calculan estos resultados?')}</h2><p>{rest}</p><p>{odds}</p><p>{source}</p>{s.link(t('/line-movement.html','/movimientos.html'),t('Line movement','Movimiento de líneas'))}</aside></main><script>{JS}</script>{foot}''')
        s.urls.add(url)
