"""Build public static pages from the GitHub archive without credentials or network calls."""
import sys, preview_center as previews, daily_report, trends, power_rankings as power
import re, json, hashlib, unicodedata, shutil, datetime
from html import escape as e
from pathlib import Path
from collections import defaultdict
from xml.etree import ElementTree as ET
from refresh import leagues,load

base='https://www.winning4upicks.com'
out=Path('dist')
now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M')
sports=dict(nfl='NFL',nba='NBA & WNBA',nhl='NHL',mlb='MLB',ncaaf='College football',ncaab='College basketball',soccer='Soccer',tennis='Tennis')
units=dict(mlb='runs',nhl='goals',soccer='goals')
template=Path('nba.html').read_text()
consent=template.split('<style>')[1].split('</style>')[0]
header=template[template.index('<body>'):template.index('<main>')]
footer=template[template.index('<footer>'):]
urls=set()
def slug(value):
    return re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().lower()).strip('-')
def path(kind,label,*names):
    text=' '.join((label,*names))
    key=hashlib.sha256(json.dumps([label,*names]).encode()).hexdigest()[:10]
    return '/'+kind+'/'+slug(text)[:125]+'-'+key+'.html'
def team(l,a):return path('profiles',l,a)
def pair(l,a,b):return path('matchups',l,*sorted((a,b)))
def link(url,name):return f'<a href="{url}">{e(name)}</a>'
def nav(s):
    return s.replace('<nav>','<nav><a href="/daily.html">Daily</a><a href="/previews.html">Previews</a><a href="/trends.html">Trends</a><a href="/power-rankings.html">Rankings</a><a href="/matchups.html">Matchups</a>',1)
def absolute(s):return re.sub('href="([a-z-]+[.]html)"',r'href="/\1"',s)
def page(url,title,desc,body,trail,entities=(),index=True):
    if index:urls.add(base+url)
    crumbs=[('/', 'Home')]+trail+[(url,title)]
    graph=[{'@type':'WebPage','url':base+url,'name':title,'description':desc,'inLanguage':'en',
            'publisher':{'@type':'Organization','name':'Winning4U Picks','url':base+'/'},
            'about':[{'@type':kind,'name':name} for kind,name in entities]},
           {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':n,'item':base+p} for i,(p,n) in enumerate(crumbs,1)]}]
    ld=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=True).replace('<',r'\u003c')
    meta='' if index else '<meta name="robots" content="noindex,follow">'
    crumbs_html=' / '.join(link(p,n) for p,n in crumbs[:-1])
    f=out/url[1:]
    f.parent.mkdir(exist_ok=True,parents=True)
    f.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Winning4U Picks</title><meta name="description" content="{e(desc)}">{meta}
<link rel="canonical" href="{base+url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{base+url}">
<link rel="stylesheet" href="/assets/site.css"><link rel="stylesheet" href="/archive.css"><style>{consent}</style>
<script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script></head>
{nav(absolute(header))}<main><section><div class="path">{crumbs_html}</div>{body}
<p class="sources">Source · <a href="https://the-odds-api.com/">The Odds API</a>. Winning4U calculates records from collected finals only. Coverage rotates and may have gaps. Dates use scheduled start times in UTC. Confirm fixtures with the organizer. No paid selections appear here.</p></section></main>{absolute(footer)}''',encoding='utf8')
def record(rows):
    return '–'.join(str(sum(v==c for v in rows)) for c in 'WLD')
def result(d):return 'W' if d>0 else 'L' if d<0 else 'D'
def line(date,text,value):
    return f'<div class="row"><time datetime="{date}Z">{date[:10]}</time><div>{text}</div><strong>{value}</strong></div>'
def final(g,name):
    date,l,a,b,m,total=g
    d=m if a==name else -m
    score='' if l in ('ATP','WTA') else f' {(total+d)//2}–{(total-d)//2}'
    return result(d)+score
def tile(p,tag,name,sub):
    return f'<a class="tile" href="{p}"><small>{e(tag)}</small><strong>{e(name)} ↗</strong><span class="mini">{e(sub)}</span></a>'
def panel(name,history,unit):
    recent=history[:5]
    form=[result(d) for d,_ in recent]
    badges=''.join(f'<b class="{c}">{c}</b>' for c in form)
    text=f'<div class="panel"><small>Last {len(form)} · newest first</small><h3>{e(name)}</h3>'
    if not form:return text.replace('Last 0 · newest first','Form')+'<p>No collected finals yet.</p></div>'
    text+=f'<div class="runs">{badges}</div><span class="metric">{record(form)}</span><span class="mini">Wins · losses · draws / ties</span>'
    if unit:
        avg=lambda xs:sum(xs)/len(xs)
        scored=avg([(g[5]+d)/2 for d,g in recent])
        allowed=avg([(g[5]-d)/2 for d,g in recent])
        text+=f'<p>{scored:.2f} {unit} scored and {allowed:.2f} conceded per game. Average margin {scored-allowed:+.2f}.</p>'
        if len(recent)>=2:
            delta=recent[0][0]-recent[1][0]
            old=recent[1][1]
            opp=old[3] if name==old[2] else old[2]
            text+=f'<p>Latest margin {recent[0][0]:+d}, compared with {recent[1][0]:+d} against {e(opp)} on {old[0][:10]}. Change: {delta:+d}. Opponents and venues can differ.</p>'
        if len(history)>=10:
            old=avg([d for d,_ in history[5:10]])
            text+=f'<p>Margin change vs. the previous five games: {scored-allowed-old:+.2f} {unit} per game.</p>'
    elif len(history)>=10:
        text+=f'<p>Wins in the previous five matches: {sum(d>0 for d,_ in history[5:10])}.</p>'
    return text+'</div>'
def heading(tag,name,desc):
    return f'<small>{e(tag)}</small><h1>{e(name)}</h1><p class="lead">{e(desc)}</p>'
def field(k):return '/directory/'+k+'.html'
root='/matchups.html'
def build(k,data):
    sport=sports[k]
    tennis=k=='tennis'
    noun='players' if tennis else 'teams'
    unit=None if tennis else units.get(k,'points')
    hub=field(k)
    trail=[(root,'Matchups'),(hub,sport)]
    by=defaultdict(list)
    meetings=defaultdict(list)
    fixtures=defaultdict(list)
    schedule=defaultdict(list)
    for g in sorted(data.get('games',{}).values(),reverse=True):
        date,l,a,b,m,total=g
        by[l,a].append((m,g));by[l,b].append((-m,g))
        meetings[l,*sorted((a,b))].append(g)
    for group in data.get('fixtures',{}).values():
        for date,l,a,b in group:
            if date<=now or not a or not b or a==b:continue
            fixtures[l,*sorted((a,b))].append(date)
            for x,y in ((a,b),(b,a)):
                schedule[l,x].append((date,y));by[l,x]
    pairs=set(meetings)|set(fixtures)
    daily='<p class="lead">'+link('/daily.html#'+k,sport+' daily results and trends →')+'</p>'
    daily+='<p class="lead">'+link(trends.route(k),sport+' statistics →')+'</p>'
    daily+='<p class="lead">'+link(power.route(k),sport+' power rankings →')+'</p>'
    directory=[]
    def fixture(l,a,b,date):
        dest=previews.route(sys.modules[__name__],date,l,a,b) if previews.upcoming(sys.modules[__name__],date) else pair(l,a,b)
        return line(date,link(dest,a+' vs '+b),date[11:]+' UTC')
    def log(l,a):
        rows=by[l,a]
        if not rows:return ''
        text='<h3>'+link(team(l,a),a)+'</h3>'
        for d,g in rows[:10]:
            other=g[3] if a==g[2] else g[2]
            text+=line(g[0],link(pair(l,a,other),'vs '+other),final(g,a))
        return text
    for (l,a),rows in sorted(by.items()):
        dest=team(l,a)
        games=len(rows)
        rec=record([result(d) for d,g in rows])
        status=f'{games} finals · {rec}' if games else 'Scheduled only'
        directory.append(tile(dest,l,a,status))
        desc=f'{a} in {l}. '
        if games:
            desc+=f'Across {games} archived {"finals" if games!=1 else "final"}, the record is {rec} (wins–losses–ties). Latest result on {rows[0][1][0][:10]} UTC: {final(rows[0][1],a)} against '+(rows[0][1][3] if a==rows[0][1][2] else rows[0][1][2])+'.'
        else:desc+='The first recorded result is still pending.'
        body=heading(l+' / '+('Player' if tennis else 'Team'),a,desc)+panel(a,rows,unit)
        if schedule[l,a]:
            body+='<h2>Scheduled meetings</h2>'+''.join(fixture(l,a,b,date) for date,b in sorted(schedule[l,a])[:10])
        if games:body+='<h2>Recent results</h2>'+log(l,a)
        body+='<p class="lead">'+link('/'+k+'.html#match','Compare '+noun+' in '+sport)+'</p>'
        if games:body+='<p class="lead">'+link(trends.route(k)+'#'+trends.anchor(l,a),'View splits and statistics →')+'</p>'
        body+=daily
        page(dest,f'{a} | {l} form and results',desc,body,trail,[('Person' if tennis else 'SportsTeam',a)],games>=2)
    recent=[]
    for l,a,b in sorted(pairs):
        games=meetings[l,a,b]
        starts=sorted(fixtures[l,a,b])
        title=f'{a} vs {b}'
        desc=f'{l} · '
        if games:
            wa=sum((g[4] if g[2]==a else -g[4])>0 for g in games)
            ties=sum(g[4]==0 for g in games)
            desc+=f'{len(games)} archived meeting'+('s' if len(games)!=1 else '')+f'. Wins for {a}: {wa}. Wins for {b}: {len(games)-wa-ties}. Ties: {ties}. Latest meeting {games[0][0][:10]} UTC.'
            recent.append((games[0][0],line(games[0][0],link(pair(l,a,b),title),e(l))))
        else:desc+='No previous meeting in this archive. Earlier games may exist.'
        body=heading(l+' / Head to head',title,desc)
        if not tennis and games:
            margins=[g[4] if g[2]==a else -g[4] for g in games]
            body+=f'<p>Across these meetings the teams combined for {sum(g[5] for g in games)/len(games):.2f} {unit} per game. Average margin for {e(a)}: {sum(margins)/len(games):+.2f} {unit}.</p>'
        for date in starts:
            if previews.upcoming(sys.modules[__name__],date):
                body+='<p class="lead">'+link(previews.route(sys.modules[__name__],date,l,a,b),'Preview · '+date.replace('T',' ')+' UTC →')+'</p>'
        if starts:body+='<h2>Scheduled starts</h2>'+''.join(line(d,e(l),d[11:]+' UTC') for d in starts)
        if games:
            body+='<h2>Meetings</h2><p>Results from '+e(a)+'’s perspective, newest first.</p>'+''.join(line(g[0],e(l),final(g,a)) for g in games[:20])
        body+='<h2>Recent form</h2><div class="pairs">'+''.join(panel(x,by[l,x],unit) for x in [a,b])+'</div>'
        for x in [a,b]:
            body+=log(l,x) if by[l,x] else '<p class="lead">'+link(team(l,x),x)+'</p>'
        rich=len(games)>=2 or min(len(by[l,a]),len(by[l,b]))>=2
        body+=daily
        page(pair(l,a,b),title+' | '+l+' head to head',desc,body,trail,[('Person' if tennis else 'SportsTeam',x) for x in [a,b]],rich)
    body=heading('Winning4U / Archive',sport+' matchups',f'{len(by)} {noun} · {len(pairs)} pairings. Records show wins, losses and ties across collected games only.')
    body+='<p class="lead">'+link('/'+k+'.html#league','Schedules, injury reports and rankings')+'</p>'
    if data.get('checks'):
        checked=max(data['checks'].values())[:16].replace('T',' ')
        body+=f'<p class="mini">Most recent league check in this sport · {checked} UTC. Individual leagues may have earlier updates.</p>'
    if fixtures and any(fixtures.values()):
        body+='<h2>On the schedule</h2>'+''.join(fixture(l,a,b,d) for d,l,a,b in sorted((d,*p) for p,dates in fixtures.items() for d in dates)[:60])
    if recent:body+='<h2>Latest matchups</h2>'+''.join(row for date,row in sorted(recent,reverse=True)[:12])
    if directory:
        body+='<h2>'+noun.title()+'''</h2><label for="finder">Find a name or competition</label><input id="finder" type="search" placeholder="Search this list"><div class="grid">'''+''.join(directory)+'''</div><p id="empty" hidden>No matches. Try another spelling.</p><script>
const find=document.querySelector('#finder'),fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
find.oninput=()=>{let count=0;for(const el of document.querySelectorAll('.grid .tile')){el.hidden=!fold(el.textContent).includes(fold(find.value.trim()));if(!el.hidden)count++}document.querySelector('#empty').hidden=!!count}
</script>'''
    else:body+='<p>Waiting for covered fixtures or results. Check the schedule above.</p>'
    body+=daily
    page(hub,sport+' | '+noun.title()+' and matchups',f'{sport} results, head-to-head records and recent form for {len(by)} '+noun+'.',body,trail[:1],index=len(recent)>=3)
    return tile(hub,noun,sport,f'{len(by)} {noun} · {len(pairs)} pairings' if by else 'Awaiting coverage')
def main():
    if out.exists():shutil.rmtree(out)
    out.mkdir()
    shutil.copytree('assets',out/'assets')
    for name in ('robots.txt','analytics.js','match.js','compare.js','archive.css','daily.css','trends.css','power.js','power.css','previews.css','previews.js'):
        shutil.copyfile(name,out/name)
    for f in Path('.').glob('*.html'):
        if f.name in ('board-cache.html','briefing-origin.html'):continue
        text=f.read_text()
        es=f.stem in ['futbol-xg','tenis-superficies']
        k={'futbol-xg':'soccer','tenis-superficies':'tennis'}.get(f.stem,f.stem)
        if not es:text=nav(text).replace('</head>','<style>nav{flex-wrap:wrap}</style></head>')
        if es:text=text.replace('<nav>','<nav><a href="/diario.html">Análisis diario</a><a href="/previas.html">Previas</a><a href="/tendencias.html">Tendencias</a><a href="/clasificaciones.html">Clasificaciones</a>',1)
        if k in sports:
            daily_link=link(('/diario.html#' if es else '/daily.html#')+k,'Informe diario' if es else 'Daily form & results')
            text=text.replace('</h1>','</h1><p>'+daily_link+'</p>',1)
            label='Perfiles y enfrentamientos en inglés' if es else ('Browse players & matchups' if k=='tennis' else 'Browse teams & matchups')
            text=text.replace('</h1>',f'</h1><p><a class="btn" href="{field(k)}">{label} →</a></p>',1)
        if k=='research':
            text=text.replace('</h1>','</h1><p><a class="btn" href="/matchups.html">Explore team and player records →</a></p>',1)
        (out/f.name).write_text(text)
    cards=''.join(build(k,load(k)) for k in sports)
    body=heading('Winning4U / Research','Teams & matchups','Choose a sport to compare recent results, find head-to-head records and review scheduled opponents.')+'<div class="grid">'+cards+'</div><h2>How to read the archive</h2><p>Profiles cover the results collected for each competition, for up to two years. Recent form uses the latest five finals or fewer when the sample is small. Margin is the difference between scoring and conceding. Tennis uses wins and losses. Form includes the displayed matchup if already final, so it is not a pregame prediction.</p>'
    page(root,'Sports matchups, team records and player form','Compare team and player results, form and head-to-head records across eight sports categories.',body,[])
    for es in (False,True):daily_report.render(sys.modules[__name__],es)
    for es in (False,True):
        previews.build(sys.modules[__name__],es)
        power.render(sys.modules[__name__],es)
        trends.render(sys.modules[__name__],es)
        for key in ['',*sports]:
            file=out/trends.route(key,es)[1:]
            txt=file.read_text()
            if es:txt=txt.replace('<nav>','<nav><a href="/clasificaciones.html">Clasificaciones</a>',1)
            txt=txt.replace('</h1>','</h1><div class="actions">'+link(power.route(key,es),'Clasificaciones' if es else 'Power rankings')+'</div>',1)
            file.write_text(txt)
        report=out/('diario.html' if es else 'daily.html')
        text=report.read_text()
        if es:text=text.replace('<nav>','<nav><a href="/tendencias.html">Tendencias</a><a href="/clasificaciones.html">Clasificaciones</a>',1)
        for k in sports:
            lead='<article id="'+k+'">'
            start=text.index('<div class="tools">',text.index(lead))+len('<div class="tools">')
            text=text[:start]+link(previews.hub(es)+'#'+k,'Previas' if es else 'Previews')+link(power.route(k,es),'Clasificaciones' if es else 'Power rankings')+link(trends.route(k,es),'Estadísticas' if es else 'Statistics')+text[start:]
        if es:text=text.replace('<nav>','<nav><a href="/previas.html">Previas</a>',1)
        report.write_text(text)
    import board
    for es in (False,True):board.render(sys.modules[__name__],es)
    import education
    education.render(sys.modules[__name__])
    import glossary
    glossary.render(sys.modules[__name__])
    import calculators
    calculators.render(sys.modules[__name__])
    import analyzer
    analyzer.render(sys.modules[__name__])
    import briefing
    briefing.render(sys.modules[__name__])
    import editions
    editions.render(sys.modules[__name__])
    import faq
    faq.render(sys.modules[__name__])
    import seasons
    seasons.render(sys.modules[__name__])
    for f in out.rglob('*.html'):
        source=f.read_text()
        anchor='<a href="/cuotas.html">Cuotas</a>' if 'lang="es"' in source else '<a href="/odds.html">Odds</a>'
        anchor += '<a href="/aprender.html">Aprender</a>' if 'lang="es"' in source else '<a href="/learn.html">Learn</a>'
        anchor += '<a href="/glosario.html">Glosario</a>' if 'lang="es"' in source else '<a href="/glossary.html">Glossary</a>'
        anchor += '<a href="/calculadoras.html">Calculadoras</a>' if 'lang="es"' in source else '<a href="/calculators.html">Calculators</a>'
        anchor += '<a href="/comparador.html">Comparar</a>' if 'lang="es"' in source else '<a href="/analyzer.html">Compare</a>'
        anchor = ('<a href="/resumen.html">Resumen</a>' if 'lang="es"' in source else '<a href="/briefing.html">Briefing</a>') + anchor
        anchor += '<a href="/preguntas-frecuentes.html">Preguntas</a>' if 'lang="es"' in source else '<a href="/faq.html">FAQ</a>'
        anchor += '<a href="/temporadas.html">Temporadas</a>' if 'lang="es"' in source else '<a href="/seasons.html">Seasons</a>'
        f.write_text(source.replace('<nav>','<nav>'+anchor,1))
    urls.update(el.text for el in ET.parse('sitemap.xml').iterfind('.//{*}loc'))
    assert len(urls)<50000
    (out/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+e(url)+'</loc></url>' for url in sorted(urls))+'</urlset>')
    print(len(urls),'sitemap URLs')
if __name__=='__main__':main()
