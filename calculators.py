"""Build paired calculator directories and standalone pages from the same definitions."""
from pathlib import Path
from html import escape as esc
import json,shutil

# slug | title | question | formula | example | interpretation
COPY=[
('''implied-probability|Implied probability calculator|What probability does a price imply before adjusting for the bookmaker’s margin?|100 ÷ decimal odds|At +150, the decimal price is 2.50. Dividing 100 by 2.50 gives 40%. The remaining 60% is the mathematical complement.|A price describes the payout. To estimate how the market divides probability across teams, enter every outcome in the no-vig calculator.''',
'''probabilidad-implicita|Calculadora de probabilidad implícita|¿Qué probabilidad expresa una cuota antes de ajustar el margen de la casa?|100 ÷ cuota decimal|Una cuota de +150 equivale a 2,50. Al dividir 100 entre 2,50 se obtiene el 40 %. El 60 % restante es el complemento matemático.|La cuota describe el pago. Para estimar cómo se reparte la probabilidad entre equipos, introduce todos los resultados en la calculadora sin margen.'''),
('''parlay-payout|Parlay payout calculator|How much would an accumulator return if every selection wins?|Total return = stake × product of decimal odds|Two selections at 1.80 and 2.00 combine to 3.60. A stake of 10 returns 36, including 26 profit. One losing selection normally loses all 10.|Use 2 to 12 selections. Remove void legs if the operator settles them at 1.00. Same-game combinations, special pricing, taxes and payout caps can change the actual return.''',
'''pago-combinada|Calculadora de apuestas combinadas|¿Cuánto cobrarías si se cumplen todas las selecciones de una combinada?|Cobro total = importe × producto de las cuotas decimales|Dos selecciones a 1,80 y 2,00 dan una cuota de 3,60. Con 10 unidades se cobran 36, incluidas 26 de ganancia. Un fallo suele suponer perder las 10 unidades.|Usa de 2 a 12 selecciones. Retira las anuladas si la casa las liquida a 1,00. Las combinadas del mismo partido, las promociones, los impuestos y los límites pueden cambiar el cobro real.'''),
('''expected-value|Expected value calculator|What is the average net outcome under your estimated win probability?|EV = stake × (win probability × decimal odds − 1)|With 20 units at 2.10 and a 50% estimate, a win earns 22 and a loss costs 20. Their equally weighted average is +1 unit. At 45%, the same calculation gives −1.10.|The calculator converts your percentage to a fraction. A single result can differ sharply from the average. This model assumes two outcomes with no refunds or fees.''',
'''valor-esperado|Calculadora de valor esperado|¿Cuál es el resultado neto medio según tu estimación de acierto?|VE = importe × (probabilidad de acierto × cuota decimal − 1)|Con 20 unidades a 2,10 y un 50 % estimado, al acertar ganas 22 y al fallar pierdes 20. La media es +1 unidad. Con un 45 %, el mismo cálculo da −1,10.|La calculadora convierte el porcentaje en una fracción. Un resultado individual puede diferir mucho de la media. El modelo supone dos resultados sin devoluciones ni comisiones.'''),
('''no-vig|No-vig odds calculator|How do prices change when the margin is removed proportionally?|Adjusted probability = (1 ÷ price) ÷ sum of all reciprocal prices|For two sides at 1.90 each, implied probabilities total 105.26%. The excess is 5.26 percentage points. Normalizing gives each side 50% and fair decimal odds of 2.00.|Enter all mutually exclusive outcomes from a single market at the same time. Include the draw in soccer 1X2. The proportional method is an estimate and may differ from real probabilities.''',
'''sin-margen|Calculadora de cuotas sin margen|¿Cómo quedan las cuotas al retirar el margen de forma proporcional?|Probabilidad ajustada = (1 ÷ cuota) ÷ suma de los inversos de todas las cuotas|Con dos opciones a 1,90, las probabilidades suman un 105,26 %. El exceso es de 5,26 puntos porcentuales. Al normalizar, cada opción queda en un 50 % con cuota justa de 2,00.|Introduce todos los resultados mutuamente excluyentes de un mismo mercado en el mismo momento. Incluye el empate en el 1X2. El método proporcional ofrece una estimación que puede diferir de la probabilidad real.'''),
('''break-even|Break-even win rate calculator|How many wins would cover losses at a fixed price over a chosen number of decisions?|Minimum wins = round up (decisions ÷ decimal odds)|At −110, the break-even rate is 52.38%. Across 100 equal stakes, 52 wins fall short and 53 produce a positive balance.|Count settled wins and losses only. Exclude pushes and voids. This threshold assumes constant prices, equal stakes and no fees. A changing mix of odds requires a profit calculation instead.''',
'''punto-de-equilibrio|Calculadora del punto de equilibrio|¿Cuántos aciertos cubrirían las pérdidas a cuota fija en una serie de apuestas?|Aciertos mínimos = redondear hacia arriba (apuestas resueltas ÷ cuota decimal)|A −110, el umbral es del 52,38 %. Entre 100 apuestas iguales, 52 aciertos dejan pérdidas y 53 generan un saldo positivo.|Cuenta solo aciertos y fallos. Excluye empates con devolución y anulaciones. Se suponen cuotas e importes constantes y sin comisiones. Si las cuotas varían, calcula el beneficio real.'''),
('''roi|Betting ROI and performance calculator|What share of your total stakes did you gain or lose after expenses?|ROI = 100 × (returns − stakes − costs) ÷ stakes|A total stake of 500, returns of 540 including returned stakes, and costs of 15 yield 25 net profit and 5% ROI. A 10-unit reference size makes that 2.5 units.|Use one period and currency. Exclude canceled wagers from both totals. Include losing stakes. Count each fee once. ROI here measures return on turnover, not growth of an initial balance.''',
'''rendimiento|Calculadora de rendimiento y ROI|¿Qué porcentaje del importe apostado ganaste o perdiste tras descontar gastos?|ROI = 100 × (cobros − importes apostados − gastos) ÷ importes apostados|Con 500 apostados, 540 cobrados incluido el capital devuelto y 15 de gastos, el beneficio neto es 25 y el ROI es un 5 %. Si cada unidad vale 10, equivale a 2,5 unidades.|Usa el mismo período y moneda. Excluye las anuladas de ambos totales. Incluye los importes perdidos. Cuenta cada gasto una vez. Aquí el rendimiento se mide sobre el volumen apostado, no sobre el saldo inicial.'''),
('''closing-line-value|Closing line value calculator|How does your earlier price compare with the final pregame price for the same selection?|Price CLV = 100 × (earlier decimal odds ÷ closing decimal odds − 1)|An earlier price of 2.10 versus a confirmed close of 2.00 gives +5%. Reversing the two prices gives about −4.76% because the denominator changes.|Compare the same side, period, line and settlement rules. A change from −3 to −3.5 changes the contract. A last snapshot may precede the close. This price-only metric ignores changes in margin and cannot measure realized profit.''',
'''valor-al-cierre|Calculadora de valor al cierre (CLV)|¿Cómo se compara tu cuota anterior con la última cuota previa al inicio para la misma selección?|CLV de precio = 100 × (cuota anterior ÷ cuota de cierre − 1)|Una cuota anterior de 2,10 frente a un cierre confirmado de 2,00 da +5 %. Invertir las cuotas da aproximadamente −4,76 % porque cambia el denominador.|Compara la misma selección, período, línea y reglas. Pasar de −3 a −3,5 cambia las condiciones. La última captura puede ser anterior al cierre. Este indicador no ajusta cambios del margen ni mide ganancias reales.''')]
FIELDS=[
[('Odds','Cuota','+150')],
[('Stake','Importe','10'),('Leg','Selección','1.80'),('Leg','Selección','2.00')],
[('Stake','Importe','20'),('Odds','Cuota','2.10'),('Estimated win probability (%)','Probabilidad estimada de acierto (%)','50')],
[('Outcome','Resultado','1.90'),('Outcome','Resultado','1.90')],
[('Odds','Cuota','-110'),('Decisions','Apuestas resueltas','100')],
[('Total staked','Total apostado','500'),('Total returned including stakes','Cobros con capital devuelto','540'),('Costs','Gastos','15'),('Value of one unit','Valor de una unidad','10')],
[('Earlier odds','Cuota anterior','2.10'),('Confirmed closing odds','Cuota de cierre confirmada','2.00')]]
BOOKS=[[pair[i].split('|') for pair in COPY] for i in (0,1)]
def route(i,j=-1):
    root=['/calculators','/calculadoras'][i]
    return root+('/'+BOOKS[i][j][0] if j>=0 else '')+'.html'

def render(site):
    shutil.copyfile('calculators.js',site.out/'calculators.js')
    for i,book in enumerate(BOOKS):
        def t(a,b):return b if i else a
        lang=t('en','es')
        hub=t('Sports betting calculators','Calculadoras de apuestas deportivas')
        intro=t('Compare prices, check payout math and review past results with seven free calculators. Use any currency or consistent unit.','Compara cuotas, comprueba pagos y revisa resultados anteriores con siete calculadoras gratuitas. Usa cualquier moneda o una unidad constante.')
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        head=site.absolute(src[src.index('<body>'):src.index('<main>')])
        if not i:head=site.nav(head)
        foot=site.absolute(src[src.index('<footer>'):])
        for j in range(-1,7):
            url=site.base+route(i,j)
            site.urls.add(url)
            if j==-1:
                title,desc=hub,intro
                body='<div class="tiles">'+''.join(f'<a href="{route(i,k)}"><small>0{k+1} / 07</small><h2>{esc(row[1])}</h2><p>{esc(row[2])}</p><b>{t("Open","Abrir")} →</b></a>' for k,row in enumerate(book))+'</div>'
                data={'@type':'CollectionPage','mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','name':row[1],'position':k+1,'url':site.base+route(i,k)} for k,row in enumerate(book)]}}
            else:
                slug,title,desc,formula,example,note=book[j]
                data={'@type':'WebApplication','applicationCategory':'CalculatorApplication','operatingSystem':'Any','isAccessibleForFree':True}
                fields=''
                for k,f in enumerate(FIELDS[j]):
                    repeat=f[0] in ('Leg','Outcome')
                    label=f[i]+(' '+str(k+1-int(j==1)) if repeat else '')
                    value=f[2].replace('.',t('.',','))
                    fields+=f'<label>{label}<input type="text" spellcheck="false" autocomplete="off" value="{value}"></label>'
                changes='' if j not in (1,3) else f'<div class="row"><button type="button" id="add">+ {t("Add","Añadir")}</button><button type="button" id="remove" disabled>− {t("Remove last","Quitar última")}</button></div>'
                tips=t('Odds formats: decimal 2.50 or 2,50 · American +150 or −110 (sign required) · fractional 3/2.','Formatos de cuota: decimal 2,50 o 2.50 · americana +150 o −110 (con signo) · fraccionaria 3/2.') if j!=5 else t('Enter amounts without currency symbols or thousands separators.','Introduce importes sin símbolos monetarios ni separadores de miles.')
                body=f'''<noscript>{t("Enable JavaScript for interactive results.","Activa JavaScript para obtener resultados interactivos.")}</noscript>
<div class="box"><div><p>{tips}</p><form id="math" data-tool="{j}" hidden><div id="inputs">{fields}</div>{changes}<button type="reset">{t("Restore example","Restaurar ejemplo")}</button></form></div>
<div class="result"><small>{t("Calculated result","Resultado calculado")}</small><output id="answer" aria-live="polite" aria-atomic="true"></output><p>{esc(formula)}</p></div></div>
<div class="tiles"><section><h2>{t("Worked example","Ejemplo resuelto")}</h2><p>{esc(example)}</p></section><section><h2>{t("How to read it","Cómo interpretarlo")}</h2><p>{esc(note)}</p></section></div>
<div class="row"><a href="{route(i)}">← {hub}</a><a href="{route(i,(j+1)%7)}">{book[(j+1)%7][1]} →</a></div>'''
            data.update(name=title,url=url,description=desc,inLanguage=lang)
            crumbs=[('Winning4U','/'),(hub,route(i))]+([(title,route(i,j))] if j>=0 else [])
            bc={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':k+1,'name':name,'item':site.base+path} for k,(name,path) in enumerate(crumbs)]}
            ld=json.dumps({'@context':'https://schema.org','@graph':[data,bc]}).replace('<',r'\u003c')
            alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+route(k,j)}">' for k,l in [(0,'en'),(1,'es'),(0,'x-default')])
            js='<script defer src="/calculators.js"></script>' if j>=0 else ''
            dest=site.out/route(i,j)[1:]
            dest.parent.mkdir(exist_ok=True)
            dest.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | Winning4U Picks</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">{alt}
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{STYLE}</style><script type="application/ld+json">{ld}</script>{js}<script defer src="/analytics.js"></script></head>
{head}<main id="calc"><div class="row"><a href="{route(i)}">{t("Calculators","Calculadoras")} / {t("All","Todas") if j<0 else f"0{j+1}"}</a><a hreflang="{t("es","en")}" href="{route(1-i,j)}">{t("Español","English")} ↗</a></div>
<h1>{esc(title)}</h1><p>{esc(desc)}</p>{body}
<div class="row"><a href="/tools.html">{t("Odds converter","Conversor de cuotas (EN)")}</a><a href="{t("/learn.html","/aprender.html")}">{t("Guides","Guías")}</a><a href="{t("/glossary.html","/glosario.html")}">{t("Glossary","Glosario")}</a></div>
<p>{t("21+ · Educational examples only. Results update in your browser and do not predict outcomes. You can lose the entire stake.","21+ · Ejemplos educativos. Los cálculos se actualizan en tu navegador y no predicen resultados. Puedes perder todo lo apostado.")}</p></main>{foot}''')

STYLE="""
#calc{padding:22px 0 44px;max-width:1060px;overflow-wrap:anywhere}#calc h1{font-size:clamp(42px,7vw,82px);line-height:1}#calc h2{font-size:34px;line-height:1.05;margin:12px 0}#calc p{color:#c6d2d6;max-width:75ch}
#calc .row{display:flex;flex-wrap:wrap;gap:14px;justify-content:space-between;margin:20px 0;color:var(--lime)}#calc .tiles,#calc .box{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(350px,100%),1fr));gap:16px;margin:26px 0}
#calc .tiles>*,#calc .box>div{padding:clamp(18px,3vw,30px);border:1px solid #34434b;border-radius:16px;background:#141e23;min-width:0}#calc .tiles a:hover{border-color:var(--lime)}#calc b{color:var(--lime)}#calc .box .result{background:#1a2b29;border-top:4px solid var(--lime)}
#calc input{background:#091215;color:white;border:1px solid #52646a;font-variant-numeric:tabular-nums}#calc button{background:var(--lime);color:#091215;font-weight:bold}#calc button:disabled{opacity:.55}#calc output{color:#fff}#calc output div{padding:10px 0;border-bottom:1px solid #425453}#calc output b{display:block;font-size:22px}#calc output div:first-child b{font-size:clamp(28px,4vw,44px)}#calc output.error{color:#ffb5a8}#calc a:hover{text-decoration:underline}
"""
