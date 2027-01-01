"""Generate static topic pages and bilingual search from reviewed question pairs."""
from pathlib import Path
from html import escape as e
import json,re
HUB=['/faq.html','/preguntas-frecuentes.html']
def route(i,g):
    return HUB[i] if g is None else ['/faq/','/preguntas/'][i]+g['slug'][i]+'.html'

def load():
    groups=[]
    seen=set()
    for line in Path('answers.txt').read_text(encoding='utf8').splitlines():
        if not line.strip():continue
        if line.startswith('#'):
            a,b,c,d,u,v=line[1:].split('|')
            groups.append(dict(slug=[a,b],labels=[c,d],links=[u,v],rows=[]))
        else:
            key,q,a,p,b=line.split('|')
            if key in seen or not re.fullmatch('[a-z0-9-]+',key) or not all([q,a,p,b]):raise ValueError(line)
            seen.add(key)
            groups[-1]['rows'].append((key,[q,p],[a,b]))
    return groups

def render(site):
    groups=load()
    total=sum(len(g['rows']) for g in groups)
    for i,lang in enumerate(['en','es']):
        def t(a,b):return b if i else a
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        head=site.absolute(src[src.index('<body>'):src.index('<main>')])
        if not i:head=site.nav(head)
        foot=site.absolute(src[src.index('<footer>'):])
        hub=t('Sports betting questions and answers','Preguntas frecuentes sobre apuestas deportivas')
        for group in [None,*groups]:
            path=route(i,group)
            url=site.base+path
            site.urls.add(url)
            title=group['labels'][i]+t(' FAQ',' · Preguntas frecuentes') if group else hub
            subset=[group] if group else groups
            n=sum(len(g['rows']) for g in subset)
            desc=t(f'Search {total} sports betting answers in English and Spanish, covering odds, settlement rules, sports statistics, performance and gambling support.',f'Busca entre {total} respuestas en español e inglés sobre cuotas, liquidación de apuestas, estadísticas deportivas, rendimiento y apoyo.')
            if group:desc=t(f'{n} answers on {group["labels"][i].lower()}. ',f'{n} respuestas sobre {group["labels"][i].lower()}. ')+group['rows'][0][1][i]+' '+group['rows'][1][1][i]
            switch=f'<a id="faqlang" href="{route(1-i,group)}" hreflang="{t("es","en")}">{t("Español","English")} ↗</a>'
            body=f'<div class="bar"><a href="{HUB[i]}">{t("All questions","Todas las preguntas")} · {total}</a>{switch}</div><h1>{e(title)}</h1>'
            if not group:
                body+=f'<p>{desc}</p><aside id="featured" hidden><small>{t("Question of the day","Pregunta del día")}</small><br><a id="dailyQ"></a></aside>'
            else:
                body+='<p>'+t('Select a question to read the answer. Each answer has its own link.','Elige una pregunta para leer la respuesta. Cada respuesta tiene su propio enlace.')+'</p>'
            body+=f'''<div id="searchbox" hidden><label>{t('Search in English or Spanish','Buscar en español o inglés')}<input id="quest" type="search" placeholder="Odds, cuotas, ATS…" autocomplete="off"></label><button id="clearQ">{t('Clear','Borrar')}</button><output aria-live="polite" id="matches"></output></div>'''
            index=[];entries=[]
            if not group:body+='<div class="topics">'
            for g in subset:
                label=g['labels'][i]
                if not group:
                    body+=f'<a class="topic" href="{route(i,g)}"><small>{len(g["rows"])} {t("answers","respuestas")}</small><h2>{e(label)} ↗</h2><p>{e(g["rows"][0][1][i])}</p></a>'
                    entries.append({'@type':'ListItem','position':len(entries)+1,'name':label,'url':site.base+route(i,g)})
                for key,qs,answers in g['rows']:
                    q,a=qs[i],answers[i]
                    dest=route(i,g)+'#'+key
                    index.append([q,dest,label,' '.join(qs+answers+g['labels'])])
                    if not group:continue
                    entries.append({'@type':'Question','name':q,'url':site.base+dest,'acceptedAnswer':{'@type':'Answer','text':a}})
                    body+=f'''<details id="{key}"><summary>{e(q)}</summary><p>{e(a)}</p><div class="bar"><a href="#{key}">{t("Link to answer","Enlace a la respuesta")} #</a><a href="{route(1-i,g)}#{key}" hreflang="{t("es","en")}">{t("Español","English")} ↗</a></div></details>'''
            if not group:
                body+='</div><div id="hits" hidden></div>'
                schema={'@type':'CollectionPage','mainEntity':{'@type':'ItemList','itemListElement':entries}}
            else:
                schema={'@type':'FAQPage','mainEntity':entries}
                support=group['slug'][0]=='safer-play'
                if support:
                    body+='<aside><b>'+t('Help and resources','Ayuda y recursos')+'</b><p><a href="https://gamblingtherapy.org/">Gambling Therapy ↗</a> · <a href="https://www.nhs.uk/live-well/addiction-support/gambling-addiction/">NHS (UK, EN) ↗</a></p></aside>'
                body+='<div class="bar">'+site.link(group['links'][i],t('More on this topic','Más sobre este tema')+(' (EN)' if i and support else '')+' →')+site.link(HUB[i],t('Search all topics','Buscar en todos los temas'))+'</div>'
                body+='<h2>'+t('Other topics','Otros temas')+'</h2><div class="bar">'+''.join(site.link(route(i,g),g['labels'][i]) for g in groups if g!=group)+'</div>'
            body+='<p>'+t('21+ · Examples use hypothetical amounts. Market rules vary. You can lose your full stake.','21+ · Los ejemplos usan importes hipotéticos. Las reglas varían. Puedes perder todo lo apostado.')+'</p>'
            schema.update(url=url,name=title,description=desc,inLanguage=lang,publisher={'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'})
            trail=[('Winning4U','/'),(hub,HUB[i])]+([(title,path)] if group else [])
            crumbs={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':j,'name':name,'item':site.base+dest} for j,(name,dest) in enumerate(trail,1)]}
            ld=json.dumps({'@context':'https://schema.org','@graph':[schema,crumbs]}).replace('<',r'\u003c')
            alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+route(j,group)}">' for l,j in [('en',0),('es',1),('x-default',0)])
            payload=json.dumps(index,ensure_ascii=False).replace('<',r'\u003c')
            file=site.out/path[1:]
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Winning4U Picks</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{alt}<meta property="og:url" content="{url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{CSS}</style><script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script></head>
{head}<main id="faq">{body}</main><script type="application/json" id="qdata">{payload}</script><script>{SCRIPT}</script>{foot}''',encoding='utf8')

CSS="""
#faq{max-width:1040px;padding:24px 0 50px;overflow-wrap:anywhere}#faq [hidden]{display:none!important}
#faq h1{font-size:clamp(44px,7vw,82px);line-height:1;max-width:23ch}#faq h2{font-size:32px;line-height:1.08;margin:14px 0}
#faq .bar,#searchbox{display:flex;align-items:center;flex-wrap:wrap;gap:12px 24px;margin:22px 0;justify-content:space-between}
#faq p{color:#c6d4d8;max-width:77ch;line-height:1.7}#faq a{color:var(--lime)}#faq a:hover{text-decoration:underline}
#faq aside{background:#17252a;border-left:4px solid var(--lime);padding:20px;margin:26px 0;border-radius:8px}
#featured a{font-size:1.3rem;font-weight:bold}#searchbox label{flex:1 1 330px;min-width:0;font-size:15px}
#searchbox input{background:#111c20;color:white;border:1px solid #506168;margin:6px 0 0;height:48px}
#searchbox button{background:var(--lime);color:#10171a;font-weight:bold}#searchbox output{margin:0}
#faq .topics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:16px}
#faq .topic,#hits a,#faq details{display:block;border:1px solid #32434a;padding:20px;border-radius:14px;background:#142025;color:white}
#faq .topic:hover,#faq details:target{border-color:var(--lime)}#hits a,#faq details{margin:12px 0}
#faq summary{cursor:pointer;font-size:1.12rem;font-weight:bold}#faq summary::marker{color:var(--lime)}
#faq details[open]{background:#182a2e}#faq details{scroll-margin-top:24px}#faq details .bar{font-size:15px;margin-bottom:0}
"""
SCRIPT=r"""
(()=>{
const $=id=>document.getElementById(id),input=$('quest'),hits=$('hits'),es=document.documentElement.lang==='es';
const rows=JSON.parse($('qdata').textContent);
const fold=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const words=rows.map(r=>fold(r[3])),details=[...document.querySelectorAll('#faq details')];
if(hits){
 const [q,url]=rows[Math.floor(Date.now()/86400000)%rows.length];
 $('dailyQ').href=url;$('dailyQ').textContent=q;$('featured').hidden=false;
}
function filter(){
 const term=fold(input.value),parts=term.split(' ');let n=0;
 if(hits){hits.replaceChildren();hits.hidden=!term;document.querySelector('.topics').hidden=!!term}
 rows.forEach(([q,url,label],i)=>{
  const ok=parts.every(w=>words[i].includes(w));if(ok)n++;
  if(!hits)details[i].hidden=!ok;
  else if(ok&&term){
   const a=document.createElement('a'),s=document.createElement('small');a.href=url;s.textContent=label;
   a.append(s,document.createElement('br'),q);hits.append(a);
  }
 });
 $('matches').textContent=n?n+' / '+rows.length:(es?'Sin resultados':'No results');
}
function reveal(){
 const target=details.find(d=>d.id===location.hash.slice(1));
 $('faqlang').hash=target?target.id:'';
 if(target){input.value='';filter();target.open=true;target.scrollIntoView()}
}
$('searchbox').hidden=false;input.oninput=filter;
$('clearQ').onclick=()=>{input.value='';filter();input.focus()};
window.addEventListener('hashchange',reveal);filter();reveal();
})();
"""
