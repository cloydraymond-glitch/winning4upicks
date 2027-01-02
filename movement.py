"""Two static pages backed by the existing rotating board."""
import datetime as dt, json, math
from collections import defaultdict
from pathlib import Path
from html import escape as h

def capture(state,now):
    cutoff=(now-dt.timedelta(days=30)).isoformat()[:16]
    archive=state.setdefault('movement',{})
    for uid in list(archive):
        if archive[uid]['start']<cutoff:del archive[uid]
    for uid,g in state.get('events',{}).items():
        if g['start']<cutoff or g['seen']>=g['start']:continue
        old=archive.get(uid,{})
        if any(g[k]!=old.get(k) for k in ('key','start','title','sport')):old={}
        data={tuple(r[:3]):r[3] for r in old.get('rows',[])}
        for market,side,book,series in g['rows']:
            key=(market,side,book)
            ticks={v[2]:v for v in data.get(key,[])}
            for pt,price,stamp in series:
                if not stamp<=g['seen']<g['start'] or not math.isfinite(price) or price<=1:continue
                if market=='h2h':pt=None
                elif market not in ('spreads','totals') or not isinstance(pt,(float,int)) or not math.isfinite(pt):continue
                ticks[stamp]=[pt,price,stamp]
            if ticks:data[key]=[ticks[d] for d in sorted(ticks)]
        archive[uid]={**g,'rows':[[*k,v] for k,v in data.items()]}

CSS="""
nav{flex-wrap:wrap}
#mv{max-width:1100px;padding:32px 4%;margin:auto;overflow-wrap:anywhere}
#mv h1{font-size:clamp(32px,5vw,62px);line-height:1.04;letter-spacing:-.04em;margin:22px 0}
#mv p,#mv small{color:#bccbd6;line-height:1.55}
#mv a,#mv summary,#mv strong{color:var(--lime,#ceff55)}
#mv .bar,#mv .quote{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}
#mv .bar{margin:18px 0}
#mv article,#mv select,#mv input,#mv .stats{background:#132134;color:white;border:1px solid #35445a;border-radius:13px;padding:15px;min-width:0}
#mv select,#mv input{max-width:100%;flex:1 1 150px;font-size:16px}
#mv .stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
#mv strong{display:block;font-size:26px;font-variant-numeric:tabular-nums}
#mv article{margin:14px 0}
#mv summary{cursor:pointer;font-weight:700;padding:9px 0}
#mv .quote{padding:14px 0;border-top:1px solid #364359;font-variant-numeric:tabular-nums}
#mv .quote>span{flex:1 1 140px}
#mv .quote details{width:100%}
#mv [hidden]{display:none}
#mv h2{font-size:23px;margin-top:34px}
#mv time{white-space:nowrap}
"""
JS="""
(()=>{
const root=document.querySelector('#mv'), fields=[...root.querySelectorAll('select,input')];
const clean=v=>v.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
function update(){
 const [sport,market,book,status,search]=fields.map(f=>f.value);
 let count=0;
 for(const group of root.querySelectorAll('section')){
 let shown=0;
 group.hidden=!!sport&&sport!==group.id;
 if(group.hidden)continue;
 for(const game of group.querySelectorAll('article')){
 let hits=0;
 const matches=clean(game.querySelector('summary').textContent).includes(clean(search.trim()));
 for(const q of game.querySelectorAll('.quote')){
 q.hidden=!(matches&&(!market||market===q.dataset.market)&&(!book||book===q.dataset.book)&&(!status||status===q.dataset.status));
 if(!q.hidden)hits++;
 }
 game.hidden=!hits;
 if(hits)shown++;
 }
 count+=shown;
 group.hidden=!shown&&!!group.querySelector('article');
 }
 root.querySelector('output').textContent=count;
}
fields.forEach(f=>f.addEventListener('input',update));
root.querySelector('button').onclick=()=>{fields.forEach(f=>f.value='');update()};
update();
})();
"""

def render(s):
    import board
    state=board.read()
    now=dt.datetime.fromisoformat(s.now)
    capture(state,now)
    archive=state['movement']
    games=[g for uid,g in archive.items() if g['rows'] and (g['start']<=s.now or uid in state.get('events',{}))]
    games.sort(key=lambda g:g['start'],reverse=True)
    games.sort(key=lambda g:g['start'] if g['start']>s.now else 'Z')
    for es in (False,True):
        def t(a,b):return b if es else a
        def num(x):return x.replace('.',',') if es else x
        lang=t('en','es')
        paths=['/line-movement.html','/movimientos.html']
        url=s.base+paths[es]
        s.urls.add(url)
        title=t('Sports betting line movement','Movimiento de líneas y cuotas deportivas')
        desc=t('Compare the first and latest recorded moneylines, point spreads and totals by sportsbook. Explore up to 30 days of past events.','Compara las primeras y últimas cuotas registradas de ganador, hándicap y totales por casa de apuestas. Consulta hasta 30 días de eventos anteriores.')
        names=s.sports.copy()
        if es:names.update(ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario',tennis='Tenis',soccer='Fútbol')
        markets=dict(h2h=t('Moneyline','Ganador'),spreads=t('Spread','Hándicap'),totals=t('Total','Total'))
        statuses=dict(move=t('Changed','Con cambios'),flat=t('Unchanged','Sin cambios'),one=t('First observation','Primera observación'))
        books=sorted({r[2] for g in games for r in g['rows']})
        def select(label,choices):
            return f'<select aria-label="{label}"><option value="">{label}</option>'+''.join(f'<option value="{h(k)}">{h(v)}</option>' for k,v in choices.items())+'</select>'
        def quote(v):
            pt,price,stamp=v
            return (num(f'{pt:+g}')+' / ' if pt is not None else '')+num(f'{price:.3f}')
        def when(stamp):return '<time datetime="'+stamp+'Z">'+stamp.replace('T',' ')+'</time>'
        sections=[];changed=observed=0
        for k,name in names.items():
            cards=[]
            for g in games:
                if g['sport']!=k:continue
                rows=[]
                for market,side,book,ticks in sorted(g['rows'],key=lambda r:r[:3]):
                    first,last=ticks[0],ticks[-1]
                    moved=any(v[:2]!=first[:2] for v in ticks)
                    status='move' if moved else 'flat' if len(ticks)>1 else 'one'
                    changed+=int(moved);observed+=int(len(ticks)>1)
                    side=({'Over':'Más de','Under':'Menos de','Draw':'Empate'}.get(side,side) if es else side)
                    diff=statuses[status]
                    if moved:
                        if first[0]!=last[0]:diff=t('Line','Línea')+' '+num(f'{last[0]-first[0]:+g}')
                        elif first[1]!=last[1]:diff=t('Odds','Cuota')+' '+num(f'{last[1]-first[1]:+.3f}')
                        else:diff=t('Returned to first quote','Volvió al valor inicial')
                    value=quote(first)
                    if len(ticks)>1:value+=' → '+quote(last)
                    trail=''.join(f'<div>{when(v[2])} · {quote(v)}</div>' for v in ticks)
                    row=f'''<div class="quote" data-market="{market}" data-book="{h(book)}" data-status="{status}"><span>{h(side)}<br><small>{markets[market]} · {h(book)}</small></span><span>{value}</span><span>{diff}</span><details><summary>{t('History','Historial')} · {len(ticks)}</summary>{trail}</details></div>'''
                    rows.append((not moved,row))
                phase=t('Past start','Inicio pasado') if g['start']<=s.now else t('Scheduled','Programado')
                cards.append(f'''<article><details><summary>{h(g['title'])}<br><small>{h(g['label'])} · {phase} · {when(g['start'])} UTC</small></summary><p>{t('Last collected','Última captura')} · {when(g['seen'])} UTC</p>{''.join(row for _,row in sorted(rows,key=lambda r:r[0]))}</details></article>''')
            empty=t('No observations in this window.','Sin observaciones en este período.')
            sections.append(f'<section id="{k}"><h2>{h(name)}</h2>'+(''.join(cards) or f'<p>{empty}</p>')+'</section>')
        filters=select(t('All sports','Todos los deportes'),names)+select(t('All markets','Todos los mercados'),markets)+select(t('All books','Todas las casas'),dict(zip(books,books)))+select(t('All changes','Todos los estados'),statuses)
        prompt=t('Team or player','Equipo o jugador')
        stats=''.join(f'<div><strong>{v}</strong>{label}</div>' for v,label in [(len(games),t('Events','Eventos')),(observed,t('Repeat quotes','Cuotas con seguimiento')),(changed,t('Changed','Con cambios'))])
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        top=s.absolute(src[src.index('<body>'):src.index('<main>')])
        if not es:top=s.nav(top)
        foot=s.absolute(src[src.index('<footer>'):])
        schema={'@context':'https://schema.org','@type':'CollectionPage','url':url,'name':title,'description':desc,'inLanguage':lang,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':s.base+'/'},'about':[{'@type':'Thing','name':v} for v in names.values()]}
        alt=''.join(f'<link rel="alternate" hreflang="{code}" href="{s.base+paths[j]}">' for code,j in [('en',0),('es',1),('x-default',0)])
        guide=t('A spread shifting from −3 to −3.5 moves the line by half a point. A price shifting from 1.90 to 1.95 at −3 changes only the payout. Compare the same selection and line across books.','Si el hándicap pasa de −3 a −3,5, la línea cambia medio punto. Si la cuota pasa de 1,90 a 1,95 con el hándicap en −3, solo cambia el pago. Compara la misma selección y línea entre casas.')
        info=t('Each row tracks one selection at one US sportsbook. Read line / decimal odds from first to latest. Moneylines show odds alone. A change requires two distinct update times. A return to the first value still counts as movement.','Cada fila sigue una selección en una casa de EE. UU. Se muestra línea / cuota decimal desde la primera hasta la última captura. Para ganador solo se indica la cuota. Se requieren dos horas de actualización distintas. Volver al valor inicial también cuenta como movimiento.')
        note=t('The Odds API · Rotating snapshots in UTC. Prices may be stale. First and last observations can differ from opening and closing lines. History shows provider update times when available. Coverage varies by sport and book.','The Odds API · Capturas rotativas en UTC. Las cuotas pueden estar desactualizadas. La primera y última captura pueden diferir de la apertura y el cierre. El historial usa la hora de actualización del proveedor cuando está disponible. La cobertura varía según el deporte y la casa.')
        (s.out/paths[es][1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | Winning4U Picks</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><link rel="stylesheet" href="/assets/site.css"><style>{s.consent}{CSS}</style><script type="application/ld+json">{json.dumps(schema)}</script><script defer src="/analytics.js"></script></head>
{top}<main id="mv"><div class="bar">{s.link(t('/odds.html','/cuotas.html'),t('Compare odds','Comparar cuotas'))}{s.link(paths[not es],t('Español','English'))}</div><h1>{title}</h1><p>{desc}</p><div class="stats">{stats}</div><p>{note}</p><small>{t('Built','Generado')} · {when(s.now)} UTC</small>
<h2>{t('How to read line movement','Cómo interpretar los movimientos')}</h2><p>{guide}</p><p>{info}</p>
<div class="bar">{filters}<input type="search" placeholder="{prompt}" aria-label="{prompt}"><button type="button" class="btn">{t('Reset','Restablecer')}</button></div><b>{t('Matching events','Eventos encontrados')} · <output aria-live="polite">{len(games)}</output></b>{''.join(sections)}</main><script>{JS}</script>{foot}''')
