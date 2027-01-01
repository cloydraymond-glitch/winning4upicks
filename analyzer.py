"""Build both language versions directly from the site's existing archive."""
import json,shutil
from datetime import date
from pathlib import Path
from html import escape as h
import board,history,power_rankings as power,trends

def dataset(site):
    archive=board.read().get('reference',{})
    result={}
    for k in site.sports:
        raw=site.load(k).get('games',{})
        lines=history.matched(raw,archive,k,site.leagues[k])
        result[k]={}
        for league in dict.fromkeys(site.leagues[k].values()):
            rows=[r for r in raw.values() if r[1]==league]
            full,early,_=power.groups(rows,date.fromisoformat(site.now[:10]),k=='tennis')
            ranks=power.ranks(full,'power')
            teams={}
            for team,games in sorted(trends.collect(rows,lines).items()):
                games_out=[]
                for g in reversed(games):
                    ats=history.line(g,'spreads')
                    total=history.line(g,'totals')
                    games_out.append([g[0],g[5],g[2],g[1],g[4],ats and ats[2],total and total[2]])
                teams[team]=dict(g=games_out,rank=ranks.get(team),power=full.get(team,early.get(team,{})).get('power'))
            result[k][league]=dict(teams=teams,count=len(rows),latest=max(rows)[0][:10] if rows else None)
    return result

def render(site):
    data=dataset(site)
    shutil.copyfile('analyzer.js',site.out/'analyzer.js')
    paths=['/analyzer.html','/comparador.html']
    for i,lang in enumerate(('en','es')):
        def t(a,b):return b if i else a
        url=site.base+paths[i]
        site.urls.add(url)
        names=site.sports.copy()
        if i:names.update(soccer='Fútbol',tennis='Tenis',ncaaf='Fútbol americano universitario',ncaab='Baloncesto universitario')
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        header=site.absolute(src[src.index('<body>'):src.index('<main>')])
        if not i:header=site.nav(header)
        footer=site.absolute(src[src.index('<footer>'):])
        title=t('Team comparison & matchup analyzer','Comparador de equipos y análisis de duelos')
        desc=t('Compare teams or tennis players in the same competition. Review recent form, scoring, power rankings, head-to-head results and available pregame lines.','Compara equipos o tenistas de una misma competición. Consulta la forma reciente, anotación, clasificaciones, enfrentamientos y líneas previas disponibles.')
        opts=cards=''
        for k,name in names.items():
            opts+=f'<option value="{k}">{h(name)}</option>'
            count=sum(v['count'] for v in data[k].values())
            cards+=f'<a href="{trends.route(k,i)}">{h(name)} · {count}</a>'
        def select(key,label,options=''):
            return f'<label>{label}<select id="{key}">{options}</select></label>'
        period=''.join(f'<option value="{v}">{t("Last","Últimos")} {v}</option>' for v in [5,10,20])
        controls=select('sport',t('Sport','Deporte'),opts)+select('league',t('Competition','Competición'))+select('period',t('Recorded games','Partidos registrados'),period)
        a=select('sideA',t('Team or player A','Equipo o tenista A'))
        b=select('sideB',t('Team or player B','Equipo o tenista B'))
        ld=json.dumps({'@context':'https://schema.org','@type':'WebApplication','applicationCategory':'SportsApplication','name':title,'url':url,'description':desc,'operatingSystem':'Any','inLanguage':lang,'isAccessibleForFree':True,'publisher':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'}})
        alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+paths[j]}">' for l,j in [('en',0),('es',1),('x-default',0)])
        payload=json.dumps(data,separators=(',',':')).replace('<',r'\u003c')
        note=t('Records show wins–losses–ties from the selected sample, newest first. Scoring compares the recent average with the preceding window of the same size. Venue labels follow the provider, including neutral sites. Head-to-head results use the full archive.','Los balances indican victorias–derrotas–empates en la muestra elegida, de más reciente a más antigua. La anotación se compara con el tramo anterior del mismo tamaño. Las sedes siguen las etiquetas del proveedor, incluso en campo neutral. Los duelos directos usan todo el archivo.')
        method=t('Power uses up to 10 games in 90 UTC days. Two to four games give a provisional score. Ranking requires five. ATS counts covers–misses–pushes. Totals count overs–unders–pushes. Only matched DraftKings pregame snapshots count. These may differ from closing lines. A dash means insufficient data.','El índice de fuerza usa hasta 10 partidos en 90 días UTC. Con dos a cuatro partidos es provisional. El puesto requiere cinco. ATS indica hándicaps cubiertos–fallados–empatados. Los totales indican más–menos–empate. Solo se usan capturas previas de DraftKings vinculadas al resultado. Pueden diferir del cierre. Una raya indica datos insuficientes.')
        (site.out/paths[i][1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} | Winning4U Picks</title><meta name="description" content="{h(desc)}"><link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{h(title)}"><meta property="og:url" content="{url}"><meta property="og:description" content="{h(desc)}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{CSS}</style><script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script><script defer src="/analyzer.js"></script></head>
{header}<main id="duel"><div class="links"><small>Winning4U / {t('Research','Análisis')}</small><a id="langLink" href="{paths[1-i]}">{t('Español','English')} ↗</a></div>
<h1>{h(title)}</h1><p>{desc}</p>
<noscript>{t('Enable JavaScript to compare participants. The reports below work without it.','Activa JavaScript para comparar participantes. Los informes de abajo funcionan sin él.')}</noscript>
<div id="controls" hidden><div class="filters">{controls}</div><div id="pair">{a}<button id="swap" aria-label="{t('Swap sides','Intercambiar lados')}">⇄</button>{b}</div></div>
<p id="status" role="status"></p><div id="report"></div>
<div class="links"><a id="tr" href="{trends.route('',i)}">{t('Full trends','Tendencias')} →</a><a id="pr" href="{power.route('',i)}">{t('Power rankings','Clasificaciones')} →</a><a id="share" hidden>{t('Link to this comparison','Enlace a esta comparación')}</a></div>
<h2>{t('How to read the comparison','Cómo interpretar la comparación')}</h2><p>{note}</p><p>{method}</p>
<h2>{t('Recorded finals by sport','Resultados registrados por deporte')}</h2><div class="links">{cards}</div><p>{t('Source','Fuente')} · <a href="https://the-odds-api.com/">The Odds API</a> · {t('Coverage rotates and may have gaps. Historical results do not predict future outcomes.','La cobertura es rotativa y puede tener lagunas. Los resultados anteriores no predicen el futuro.')}</p></main>
<script type="application/json" id="archive">{payload}</script>{footer}''')

CSS="""
#duel{max-width:1040px;overflow-wrap:anywhere;padding:28px 0}
#duel [hidden]{display:none!important}#duel h1{font-size:clamp(44px,7vw,80px);line-height:1}#duel h2{font-size:32px;margin-top:30px}
#duel p{color:#c0cdd2;max-width:82ch}#duel a{color:var(--lime)}#duel a:hover{text-decoration:underline}
#duel .links{display:flex;flex-wrap:wrap;gap:14px 24px;margin:18px 0;justify-content:space-between}
#controls{padding:20px;background:#152125;border:1px solid #35474b;border-radius:16px}
#duel .filters,#pair{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
#pair{grid-template-columns:1fr auto 1fr;align-items:center}#duel label{min-width:0;font-size:14px;color:#d8e5e6}#duel select{background:#0b1013;border:1px solid #506169;color:white;min-width:0;text-overflow:ellipsis}
#swap{background:var(--lime);font-size:20px;color:#0b1013;line-height:1}
#report table{table-layout:fixed;border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;margin:18px 0}
#report td,#report th{padding:12px 8px;text-align:center;border-bottom:1px solid #304048}
#report thead th{background:#1a2a30;color:var(--lime)}#report tbody th{text-align:left;font-weight:400;color:#c0cdd2}
#report tr:nth-child(even){background:#121b20}#report th:first-child{width:31%}#report summary{color:var(--lime);cursor:pointer;padding:10px 0}
@media(max-width:640px){#duel .filters,#pair{grid-template-columns:100%;gap:0}#swap{justify-self:center}#report table{font-size:14px}#report td,#report th{padding:10px 3px}}
"""
