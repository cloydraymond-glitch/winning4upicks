"""Bilingual lesson pairs. Add a pair to publish both routes, links and sitemap entries."""
from pathlib import Path
from html import escape as e
import json
lessons=[
('''odds-formats|American, decimal and fractional odds|Three formats can describe exactly the same price. Decimal odds include your original stake. Fractional odds describe profit per unit staked. American odds use a base of 100.
+150 = 2.50 = 3/2|A 20-unit stake at +150 earns 30 units of profit if it wins. At decimal 2.50, multiply 20 by 2.50 to get 50 back. At 3/2, multiply 20 by 3/2 for 30 profit, then add the original 20.
Reading a minus sign|At −125, the price means 125 risked for 100 profit. Divide 100 by 125 and add one to get 1.80. For positive odds, divide the quoted number by 100 and add one. Keep full precision until the last step.
At decimal 1.80, what comes back on a winning 20-unit stake?|36 total. Only 16 is profit. A loss costs the full 20.''',
'''formatos-de-cuotas|Cuotas americanas, decimales y fraccionarias|Los tres formatos pueden expresar el mismo precio. La cuota decimal incluye el importe apostado. La fraccionaria indica la ganancia por unidad arriesgada. La americana usa una base de 100.
+150 = 2,50 = 3/2|Si aciertas con 20 unidades a +150, ganas 30. Con la cuota decimal multiplicas 20 por 2,50 y recibes 50 en total. Con 3/2 multiplicas 20 por 3/2 para obtener 30 de ganancia y sumas las 20 iniciales.
Cómo leer el signo negativo|A −125 arriesgas 125 para ganar 100. Divide 100 entre 125 y suma uno para obtener 1,80. Si la cuota americana es positiva, divide la cifra entre 100 y suma uno. Redondea solo al final.
¿Cuánto recibes si aciertas con 20 unidades a cuota 1,80?|Recibes 36 en total. La ganancia es de 16. Si pierdes, pierdes las 20 unidades.'''),
('''implied-probability|Implied probability and bookmaker margin|Implied probability is the break-even win rate for a price under a simple win-or-lose settlement. Divide 100 by the decimal odds to get a percentage.
Why two sides can add up to 105%|Suppose both sides of a two-way market pay 1.90. Each implies 52.63%. Together they total 105.26%. The extra 5.26 percentage points are the overround. This is a pricing measure, not the book’s realized profit.
Removing the margin proportionally|Divide each implied percentage by the sum of all outcomes. Here 52.63 ÷ 105.26 gives 50% per side. This assumes the margin is distributed proportionally. It cannot tell you the true chance of winning. Include the draw in a three-way market.
What win rate breaks even at 2.50 with no refunds?|40%. In ten equal stakes, four wins return ten stakes in total. The six losses use up all the profit.''',
'''probabilidad-implicita|Probabilidad implícita y margen de la casa|La probabilidad implícita indica el porcentaje de aciertos necesario para quedar a cero si solo se puede ganar o perder. Divide 100 entre la cuota decimal.
Por qué dos resultados pueden sumar un 105 %|Si ambos lados de un mercado pagan 1,90, cada uno implica un 52,63 %. Suman un 105,26 %. El exceso de 5,26 puntos porcentuales mide el margen teórico. El beneficio real de la casa puede ser distinto.
Cómo quitar el margen proporcionalmente|Divide el porcentaje de cada resultado entre la suma de todos. Aquí 52,63 ÷ 105,26 da un 50 % por lado. El método supone que el margen se reparte proporcionalmente. La probabilidad real sigue siendo desconocida. En un mercado de tres resultados incluye el empate.
¿Qué porcentaje permite quedar a cero a cuota 2,50 sin reembolsos?|Un 40 %. En diez apuestas iguales, cuatro aciertos devuelven diez veces el importe individual. Las seis pérdidas absorben toda la ganancia.'''),
('''moneyline|Moneyline and three-way markets|A moneyline asks who wins. Before comparing prices, check which period counts and whether a draw is a separate outcome.
One match, two results|Imagine a soccer cup tie that ends 1–1 after regulation and stoppage time. The home team advances on penalties. The draw wins in a regulation-only three-way market. The home team wins in a market on who advances.
Read the settlement terms|A hockey price including overtime and shootout can differ from a regulation price on the same team. Check the market label, game period, draw rule and treatment of abandoned games before treating two prices as comparable.
A match ends level and the market says draw no bet. What happens under that rule?|The stake is refunded. A refund produces zero profit and should be recorded separately from a win.''',
'''ganador|Ganador del partido y mercados de tres resultados|El mercado de ganador pregunta quién vence. Antes de comparar cuotas, comprueba qué período cuenta y si el empate figura como resultado independiente.
Un partido, dos resultados|Imagina una eliminatoria de fútbol que termina 1–1 tras los 90 minutos y el añadido. El local pasa por penaltis. En el mercado de tres resultados del tiempo reglamentario gana el empate. En el de clasificación gana el local.
Revisa las condiciones|En hockey, una cuota que incluye prórroga y desempate puede diferir de la del tiempo reglamentario para el mismo equipo. Comprueba el período, la regla del empate y las condiciones de suspensión antes de comparar.
¿Qué ocurre si el partido acaba empatado y se indica «empate no válido»?|Se devuelve el importe apostado. La ganancia es cero. Registra el reembolso por separado de los aciertos.'''),
('''point-spreads|Point spreads and pushes|A spread adjusts the score for settlement. Add the signed handicap to the selected team’s score, then compare that adjusted score with its opponent’s.
A three-point win|A team wins 24–21. At −2.5 its adjusted score is 21.5, enough to cover. At −3 the adjusted scores tie, usually a push with the stake returned in a two-way market. At −3.5 the same team falls short.
Why the line matters|A change from −3 to −3.5 removes the refund on a three-point win. Compare the price and the handicap together. Three-way handicaps can offer an adjusted draw instead of a refund.
Does a team at +4.5 cover if it loses 102–98?|Yes. Adding 4.5 to 98 gives 102.5, half a point above 102.''',
'''handicap|Hándicap de puntos y reembolsos|El hándicap ajusta el marcador para liquidar el mercado. Suma el hándicap con su signo al marcador del equipo elegido y compáralo con el rival.
Victoria por tres puntos|Un equipo gana 24–21. Con −2,5 queda en 21,5 y supera al rival. Con −3 hay empate ajustado y normalmente se devuelve el importe en un mercado de dos opciones. Con −3,5 el equipo queda por debajo.
Por qué importa la línea|Pasar de −3 a −3,5 elimina el reembolso si el equipo gana por tres. Compara la cuota junto con el hándicap. En un mercado de tres opciones, el empate ajustado puede ser un resultado independiente.
¿Cubre el hándicap +4,5 un equipo que pierde 102–98?|Sí. Al sumar 4,5 a 98 se obtienen 102,5 puntos, medio punto por encima de 102.'''),
('''totals|Over, under and team totals|A game total measures combined scoring. A team total counts only one side. Both depend on the period covered by the market.
A 112–108 basketball game|The teams combine for 220. Over 219.5 wins and under 220.5 also wins because these are different thresholds. At exactly 220 a standard two-way whole-number total pushes. If the home team won 112–108, its team total is 112.
Check overtime|If regulation ends 100–100 and overtime adds 20 points, the regulation total stays at 200. A full-game total including overtime reaches 220. The difference comes from the settlement window.
A baseball game ends 5–3. Is the total over 8.5?|No. Eight runs are below 8.5. Confirm that the market covers the innings being counted.''',
'''totales|Más, menos y totales por equipo|El total del partido suma la anotación de ambos equipos. El total por equipo cuenta solo la de uno. En ambos casos importa el período que cubre el mercado.
Un partido de baloncesto que acaba 112–108|Los equipos suman 220 puntos. Se supera la línea de 219,5 y se queda por debajo de 220,5. Son umbrales distintos. En un mercado de dos opciones con línea de 220 suele haber reembolso. Si el local anotó 112, ese es su total individual.
Comprueba la prórroga|Si el tiempo reglamentario termina 100–100 y en la prórroga se anotan 20 puntos más, el total reglamentario sigue en 200. El total con prórroga alcanza 220. La diferencia depende del período incluido.
¿Se supera la línea de 8,5 en un partido de béisbol que termina 5–3?|No. Ocho carreras son menos de 8,5. Comprueba qué entradas incluye el mercado.'''),
('''closing-line-value|Closing line value and price history|Closing line value compares an earlier price with the final available price before play. Use the same outcome, handicap, period and settlement rules.
A price-only comparison|Suppose the earlier price was 2.10 and the verified close was 2.00. A simple decimal price comparison gives (2.10 ÷ 2.00 − 1) × 100 = +5%. This measures relative payout at equal stakes. It does not measure profit or account for changes in the bookmaker margin.
Where snapshots fall short|Winning4U collects rotating observations. Our earliest observation may come after opening and our last may precede the close by hours. Label these first seen and last seen. If the handicap moves from −3 to −4, record the point change separately.
Can a better earlier price still lose?|Yes. Relative price and game outcome answer different questions. Without a confirmed closing quote, mark closing value as unknown.''',
'''valor-al-cierre|Valor al cierre e historial de cuotas|El valor al cierre compara una cuota anterior con la última disponible antes del inicio. Usa el mismo resultado, hándicap, período y reglas de liquidación.
Comparación de precios|Si la cuota anterior era 2,10 y el cierre confirmado fue 2,00, la diferencia relativa es (2,10 ÷ 2,00 − 1) × 100 = +5 %. Mide la diferencia de pago con importes iguales. No mide la ganancia ni corrige cambios en el margen de la casa.
Límites de las capturas|Winning4U recoge datos por turnos. La primera observación puede ser posterior a la apertura y la última puede preceder al cierre por horas. Identifícalas como primera y última cuota observada. Si el hándicap pasa de −3 a −4, anota el cambio de puntos por separado.
¿Se puede perder con una cuota anterior más alta?|Sí. El precio relativo y el resultado del partido son cuestiones distintas. Si falta una cuota de cierre confirmada, deja el valor al cierre como desconocido.'''),
('''performance|Win rate, units and return on stakes|Win rate counts successful decisions. Return on stakes compares net profit or loss with the amount risked. The same win rate can produce very different results.
Six wins and four losses|Risk one unit each time. At decimal 1.50, six wins earn three units and four losses cost four. The result is −1 unit on ten risked, or −10%. At 2.00 the same record earns two net units, or +20%.
Build an honest record|Log every result with its date, line, price and stake. State whether refunds enter the denominator. Keep corrections visible and include losing stretches. Report membership fees separately when evaluating personal costs.
What is the return if 40 units risked produce 38 units back?|Net loss is two units. Divide −2 by 40 to get −5%. A short record cannot establish future performance.''',
'''rendimiento|Aciertos, unidades y rendimiento|El porcentaje de aciertos cuenta decisiones ganadas. El rendimiento compara la ganancia o pérdida neta con el total arriesgado. Un mismo porcentaje de aciertos puede dar resultados muy distintos.
Seis aciertos y cuatro fallos|En este ejemplo se arriesga una unidad por apuesta. A cuota 1,50 los seis aciertos generan tres unidades y los cuatro fallos cuestan cuatro. El saldo es −1 sobre diez, o −10 %. A cuota 2,00 el mismo registro genera dos unidades netas, o +20 %.
Cómo evaluar un registro|Anota fecha, línea, cuota, importe y resultado de cada operación. Indica si los reembolsos entran en el denominador. Conserva las correcciones y las rachas negativas. Separa las cuotas de suscripción al calcular el coste personal.
¿Qué rendimiento hay si se arriesgan 40 unidades y se recuperan 38?|Se pierden dos unidades. Divide −2 entre 40 para obtener −5 %. Una muestra breve no permite anticipar el rendimiento futuro.'''),
('''sports-statistics|How to compare sports statistics|Start with the opportunities behind a total. Points per possession, yards per drive and shots per minute help separate pace from efficiency.
The lower score can be more efficient|Team A scores 110 points in 100 possessions. Team B scores 105 in 90. Per 100 possessions, A scores 110 and B scores about 116.7. B used fewer opportunities more efficiently in this example.
Test a trend before trusting it|Write down the date range and sample size. Compare opponent strength, venue and missing players. Try a longer window and report whether the pattern holds. A rotating archive can omit games, so check the count against the schedule.
Is a 4–1 record stronger evidence than a 32–8 record?|Both show 80% wins. The smaller sample moves much more with one result. Neither record adjusts for opponents or establishes the chance of winning the next game.''',
'''estadisticas-deportivas|Cómo comparar estadísticas deportivas|Empieza por contar las oportunidades. Los puntos por posesión, las yardas por serie ofensiva y los tiros por minuto ayudan a separar el ritmo de la eficiencia.
Menos puntos con mayor eficiencia|El equipo A anota 110 puntos en 100 posesiones. El B anota 105 en 90. Por cada 100 posesiones, A logra 110 y B unos 116,7. En este ejemplo B aprovecha mejor sus oportunidades.
Cómo evaluar una tendencia|Anota las fechas y el tamaño de la muestra. Compara la calidad de los rivales, la sede y las bajas. Amplía el período y registra si el patrón se mantiene. Un archivo rotativo puede omitir partidos, así que contrasta la cifra con el calendario.
¿Un balance de 4–1 aporta más evidencia que uno de 32–8?|Ambos equivalen a un 80 % de victorias. Un resultado cambia mucho más la muestra pequeña. Ninguno ajusta por rival ni determina la probabilidad de ganar el próximo partido.''')]

def render(site):
    books=[[entry[i].replace('\n','|').split('|') for entry in lessons] for i in (0,1)]
    def path(i,j):
        if j<0:return ['/learn.html','/aprender.html'][i]
        return ['/learn/','/aprender/'][i]+books[i][j][0]+'.html'
    for i,book in enumerate(books):
        def t(a,b):return b if i else a
        lang=t('en','es')
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        head=site.absolute(src[src.index('<body>'):src.index('<main>')])
        if not i:head=site.nav(head)
        footer=site.absolute(src[src.index('<footer>'):])
        hub=t('Sports betting education and strategy','Guías y estrategia de apuestas deportivas')
        intro=t('Learn to read prices, check settlement rules and evaluate sports data. Each guide includes a worked example and a question you can solve on paper.','Aprende a interpretar cuotas, revisar reglas de liquidación y evaluar datos deportivos. Cada guía incluye un ejemplo resuelto y una pregunta para practicar.')
        for j in range(-1,len(book)):
            url=site.base+path(i,j)
            site.urls.add(url)
            switch=f'<a lang="{t("es","en")}" href="{path(1-i,j)}">{t("Español","English")}</a>'
            def jump(n):
                return f'<a class="unit" href="{path(i,n)}"><small>{n+1:02} &nbsp; / &nbsp; {len(book):02}</small><h2>{e(book[n][1])}</h2><p>{e(book[n][2])}</p><strong>{t("Read guide","Leer guía")} →</strong></a>'
            if j<0:
                title,desc=hub,intro
                body=f'<h1>{title}</h1><p>{intro}</p><div class="feature"><small>{t("Daily lesson","Lección del día")}</small><br><a id="today" href="{path(i,0)}">{book[0][1]}</a></div><div class="units">'+''.join(jump(n) for n in range(len(book)))+'</div>'
                body+='<script>const guides=document.querySelectorAll(".unit"),pick=guides[Math.floor(Date.now()/86400000)%guides.length],todayLink=document.getElementById("today");todayLink.href=pick.href;todayLink.textContent=pick.querySelector("h2").textContent;</script>'
                data={'@type':'CollectionPage','mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':n+1,'name':row[1],'url':site.base+path(i,n)} for n,row in enumerate(book)]}}
            else:
                slug,title,desc,a,b,c,d,q,r=book[j]
                data={'@type':'Article','headline':title,'author':{'@type':'Organization','name':'Winning4U Picks','url':site.base+'/'}}
                nxt=(j+1)%len(book)
                body=f'''<article><small>{t("Guide","Guía")} {j+1:02} / {len(book):02}</small><h1>{e(title)}</h1><p>{e(desc)}</p>
<div class="feature"><small>{t("Worked example","Ejemplo resuelto")}</small><h2>{e(a)}</h2><p>{e(b)}</p></div>
<h2>{e(c)}</h2><p>{e(d)}</p><details><summary>{e(q)} <strong>{t("Show answer","Ver respuesta")} +</strong></summary><p>{e(r)}</p></details>
<a href="{path(i,nxt)}">{t("Next","Siguiente")} → {e(book[nxt][1])}</a></article>'''
            data.update(name=title,url=url,description=desc,inLanguage=lang)
            crumb={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':n+1,'name':name,'item':site.base+dest} for n,(name,dest) in enumerate([('Winning4U','/'),(hub,path(i,-1))]+([(title,path(i,j))] if j>=0 else []))]}
            ld=json.dumps({'@context':'https://schema.org','@graph':[data,crumb]}).replace('<',r'\u003c')
            alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+path(k,j)}">' for l,k in [('en',0),('es',1),('x-default',0)])
            tools=t('<a href="/tools.html">Odds converter</a> · <a href="/odds.html">Compare odds</a> · <a href="/trends.html">Statistics</a>','<a href="/tools.html">Conversor (EN)</a> · <a href="/cuotas.html">Comparar cuotas</a> · <a href="/tendencias.html">Estadísticas</a>')
            note=t('21+ · Examples use hypothetical amounts. You can lose your entire stake. Never chase losses.','21+ · Los importes son hipotéticos. Puedes perder todo lo apostado. Evita intentar recuperar las pérdidas con más apuestas.')
            dest=site.out/path(i,j)[1:]
            dest.parent.mkdir(exist_ok=True)
            dest.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Winning4U Picks</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{alt}
<meta property="og:title" content="{e(title)}"><meta property="og:url" content="{url}"><meta property="og:description" content="{e(desc)}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}
#edu{{max-width:1040px;padding:32px 0;overflow-wrap:anywhere}}#edu article{{max-width:740px;margin:40px auto}}#edu h1{{font-size:clamp(42px,7vw,82px);margin:14px 0;line-height:1}}#edu h2{{font-size:34px;margin:14px 0}}#edu p{{color:#ced7d9;font-size:18px;line-height:1.65}}#edu a,#edu strong{{color:var(--lime)}}#edu .units{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:16px}}#edu .unit,#edu .feature,#edu details{{background:#151f24;border:1px solid #334448;border-radius:16px;padding:clamp(18px,3vw,30px)}}#edu .unit{{color:white;display:flex;flex-direction:column}}#edu .unit strong{{margin-top:auto}}#edu .unit:hover{{border-color:var(--lime)}}#edu .feature{{border-left:4px solid var(--lime);margin:30px 0}}#edu summary{{cursor:pointer}}#edu details{{margin:24px 0}}#edu .flex{{margin:0 0 28px}}#edu #today{{font-size:1.4rem;font-weight:bold}}#edu aside{{margin-top:36px;border-top:1px solid #334448;padding:22px 0}}
</style><script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script></head>{head}<main id="edu"><div class="flex"><div><a href="/">Winning4U</a> / <a href="{path(i,-1)}">{t("Learn","Aprender")}</a></div>{switch}</div>{body}<aside>{tools}<p>{note}</p></aside></main>{footer}''')
