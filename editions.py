"""Freeze the first qualifying briefing per UTC date. Only refresh.py writes history."""
from pathlib import Path
from html import escape as esc
from collections import defaultdict
from datetime import date,datetime
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import calendar,json,re
import briefing,board

ROOT=Path('saved-briefings')
SEED=Path('briefing-origin.html')
HUB=('/briefing-archive.html','/archivo-deportivo.html')
LIVE=('/briefing.html','/resumen.html')
FOLDER=('/briefings/','/resumenes/')

def route(i,day):
    return FOLDER[i]+day+'.html' if day else HUB[i]

def read():
    records={}
    for f in ([SEED] if SEED.exists() else [])+sorted(ROOT.glob('????-??-??.html')):
        item=json.loads(f.read_text(encoding='utf8'))
        day=date.fromisoformat(item['stamp'][:10]).isoformat()
        if day in records and records[day]!=item:
            raise ValueError('Conflicting saved editions '+day)
        records[day]=item
    return records

def capture(site):
    data={k:site.load(k) for k in site.sports}
    cache=board.read()
    stamps=[v[:16] for d in data.values() for v in d.get('checks',{}).values()]
    stamps.extend(v[:16] for v in cache.get('checked',{}).values())
    stamp=max((v for v in stamps if v<=site.now),default=None)
    if not stamp:return
    day=stamp[:10]
    saved=read()
    if saved and day<=max(saved):return
    known={uid for edition in saved.values() for uid in edition['finals']}
    cutoff=briefing.shift(stamp,-72)
    fresh={uid:r for d in data.values() for uid,r in d.get('games',{}).items()
           if cutoff<=r[0]<=stamp and uid not in known}
    if not fresh:
        print('No new recent finals to archive')
        return
    bodies=[]
    with TemporaryDirectory() as tmp:
        context=SimpleNamespace(**dict(vars(site),out=Path(tmp),urls=set()))
        for i in (0,1):
            briefing.write(context,data,cache,stamp,bool(i))
            html=(Path(tmp)/LIVE[i][1:]).read_text(encoding='utf8')
            bodies.append(html.split('</h1>',1)[1].split('</main>',1)[0])
    # HTML extension matches the existing workflow's Git pathspec. Never copied to dist.
    payload=json.dumps(dict(stamp=stamp,finals=fresh,bodies=bodies),separators=(',',':')).replace('<',r'\u003c')
    ROOT.mkdir(exist_ok=True)
    tmp=ROOT/(day+'.tmp')
    tmp.write_text(payload,encoding='utf8')
    tmp.replace(ROOT/(day+'.html'))
    print('Saved bilingual briefing',day,len(fresh),'new finals')

def render(site):
    records=read()
    days=sorted(records,reverse=True)
    for i,lang in enumerate(('en','es')):
        def t(a,b):return b if i else a
        hub=t('Daily sports briefing archive','Archivo de resúmenes deportivos')
        live=t('Latest briefing','Último resumen')
        months=t('January February March April May June July August September October November December',
                 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre').split()
        def month_label(month):
            y,m=month.split('-')
            return months[int(m)-1].capitalize()+' '+y
        def stamp_title(day):
            y,m,d=day.split('-')
            return t(f'{months[int(m)-1]} {int(d)}, {y}',f'{int(d)} de {months[int(m)-1]} de {y}')
        source=Path(t('nba.html','futbol-xg.html')).read_text()
        header=site.absolute(source[source.index('<body>'):source.index('<main>')])
        if not i:header=site.nav(header)
        footer=site.absolute(source[source.index('<footer>'):])
        def page(day,title,desc,content,schema):
            path=route(i,day)
            url=site.base+path
            site.urls.add(url)
            alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+route(j,day)}">' for j,l in [(0,'en'),(1,'es'),(0,'x-default')])
            trail=[('Winning4U','/'),(hub,HUB[i])]+([(title,path)] if day else [])
            schema.update(url=url,name=title,description=desc,inLanguage=lang,publisher={'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'})
            crumbs={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':n,'name':v,'item':site.base+p} for n,(v,p) in enumerate(trail,1)]}
            ld=json.dumps({'@context':'https://schema.org','@graph':[schema,crumbs]}).replace('<',r'\u003c')
            file=site.out/path[1:]
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Winning4U Picks</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">{alt}
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{briefing.CSS}{CSS}</style><script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script></head>
{header}<main id="digest"><div class="line"><a href="{LIVE[i]}">{live}</a><a href="{HUB[i]}">{hub}</a><a id="langEdition" href="{route(1-i,day)}">{t('Español','English')} ↗</a></div><h1>{esc(title)}</h1>{content}</main>
<script>function keepSection(){{document.getElementById('langEdition').hash=location.hash}}keepSection();addEventListener('hashchange',keepSection)</script>{footer}''',encoding='utf8')

        groups=defaultdict(list)
        summaries={}
        for idx,day in enumerate(days):
            entry=records[day]
            groups[day[:7]].append(day)
            finals=sorted(entry['finals'].values(),reverse=True)
            stamp=entry['stamp']
            title=t('Sports briefing','Resumen deportivo')+' · '+stamp_title(day)
            leagues=', '.join(sorted({r[1] for r in finals})[:4])
            count=len(finals)
            desc=t(f'{day} sports report with {count} newly archived results. Includes {leagues}. View scores and the schedule as recorded at {stamp[11:]} UTC.',f'Informe del {day} con {count} resultados nuevos en el archivo. Incluye {leagues}. Marcadores y calendario según el registro de las {stamp[11:]} UTC.')
            summaries[day]=f'{count} '+t('new results','resultados nuevos')+' · '+esc(leagues)
            neighbors=''
            for j,label in [(idx+1,t('← Older','← Anterior')),(idx-1,t('Newer →','Siguiente →'))]:
                if 0<=j<len(days):neighbors+=site.link(route(i,days[j]),label+' · '+days[j])
            frozen=t('Saved edition. Schedules and prices reflect this cutoff. Research links open current data.','Edición guardada. Los horarios y las cuotas corresponden a este corte. Los enlaces de análisis muestran datos actuales.')
            body=f'<p class="cut"><time datetime="{stamp}:00Z">{stamp.replace("T"," ")} UTC</time> · {frozen}</p>'
            body+='<div class="line">'+neighbors+'<a href="#finals">'+t('New results','Resultados nuevos')+f' · {count} ↓</a></div>'
            body+=entry['bodies'][i]
            body+='<section id="finals"><h2>'+t('First recorded in this archive','Primera aparición en el archivo')+'</h2><p>'+t('Finals added to this edition, including delayed reports. Times are scheduled starts in UTC.','Resultados añadidos a esta edición, incluidos los recibidos con retraso. Horas de inicio programadas en UTC.')+'</p>'
            rows=defaultdict(list)
            for s,l,a,b,m,total in finals:
                if l in ('ATP','WTA'):
                    line=esc(a if m>0 else b)+t(' beat ',' venció a ')+esc(b if m>0 else a)
                else:
                    line=esc(a)+f' <b>{(total+m)//2}–{(total-m)//2}</b> '+esc(b)
                rows[l].append(f'<li><time datetime="{s}:00Z">{s.replace("T"," ")}</time><span>{line}</span></li>')
            for name,lines in sorted(rows.items()):
                body+=f'<details><summary>{esc(name)} · {len(lines)}</summary><ul class="results">{"".join(lines)}</ul></details>'
            body+='</section><div class="line">'+neighbors+site.link(HUB[i],hub)+'</div>'
            page(day,title,desc,body,{'@type':'Article','headline':title,'temporalCoverage':stamp+':00Z','author':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'}})
        desc=t('Find past sports reports by UTC date. Review scores, streaks, matchups and price observations as they appeared in each edition.','Busca resúmenes anteriores por fecha UTC. Consulta marcadores, rachas, duelos y cuotas observadas en cada edición.')
        body='<p>'+desc+'</p><p>'+t('One edition per UTC date with newly collected finals from the past 72 hours. Only linked dates have a saved report.','Una edición por fecha UTC con nuevos resultados de las últimas 72 horas. Solo las fechas con enlace tienen un informe guardado.')+'</p>'
        body+='<div class="jump">'+''.join(site.link('#m'+m,month_label(m)) for m in groups)+'</div>'
        for m,dates in groups.items():
            y,mo=map(int,m.split('-'))
            weeknames=t('Mo Tu We Th Fr Sa Su','Lu Ma Mi Ju Vi Sá Do').split()
            body+=f'<section id="m{m}"><h2>{month_label(m)}</h2><div class="month"><table><thead><tr>'+''.join(f'<th scope="col">{v}</th>' for v in weeknames)+'</tr></thead><tbody>'
            for week in calendar.monthcalendar(y,mo):
                body+='<tr>'
                for num in week:
                    key=f'{m}-{num:02}'
                    cell=f'<a aria-label="{stamp_title(key)}" href="{route(i,key)}">{num}</a>' if key in dates else str(num or '')
                    body+='<td>'+cell+'</td>'
                body+='</tr>'
            body+='</tbody></table><div class="list">'+''.join(f'<a href="{route(i,d)}"><b>{stamp_title(d)}</b><br>{summaries[d]}</a>' for d in dates)+'</div></div></section>'
        page('',hub,desc,body,{'@type':'CollectionPage','mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':j,'url':site.base+route(i,d),'name':stamp_title(d)} for j,d in enumerate(days,1)]}})
        for name in [LIVE[i],('/daily.html','/diario.html')[i]]:
            file=site.out/name[1:]
            file.write_text(file.read_text().replace('</h1>','</h1><p><a style="color:var(--lime)" href="'+HUB[i]+'">'+hub+' →</a></p>',1))

CSS="""
#digest .month{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));align-items:start;gap:24px;margin:20px 0}
#digest table{width:100%;table-layout:fixed;border-collapse:collapse;text-align:center}
#digest td,#digest th{text-align:center;padding:3px 0;height:44px;color:#acbdc5}
#digest td a{display:block;line-height:40px;border-radius:8px;background:var(--lime);color:#101715;font-weight:bold}
#digest .list a,#digest .cut{display:block;background:#18242a;padding:16px;margin-bottom:10px;border-radius:10px;color:white}
#digest .cut{border-left:4px solid var(--lime)}#digest summary{cursor:pointer;padding:12px;color:var(--lime)}
#digest .results{padding:0}#digest .results li{display:flex;gap:12px 22px;flex-wrap:wrap;border-top:1px solid #34414a;padding:10px 0}
#digest time{color:#bbced4;font-variant-numeric:tabular-nums}
"""
