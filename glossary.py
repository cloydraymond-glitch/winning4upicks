"""One row per concept. English and Spanish share a stable fragment derived from the English label."""
from pathlib import Path
from html import escape as h
import json,re,unicodedata

DATA="""#Basics|Conceptos básicos
Sportsbook|Casa de apuestas|An operator that offers prices and settles wagers under published rules.|Operador que ofrece cuotas y liquida apuestas según sus reglas publicadas.
Betting exchange|Bolsa de apuestas|A marketplace where customers take opposing positions. The platform may charge commission.|Mercado donde los usuarios toman posiciones opuestas. La plataforma puede cobrar comisión.
Market|Mercado|A specific question about an event, such as which team scores first.|Pregunta concreta sobre un evento, como qué equipo marcará primero.
Selection|Selección|One possible answer in a market, such as a draw in a soccer match.|Una opción dentro de un mercado, como el empate en un partido de fútbol.
Stake|Importe apostado|The amount placed on a wager before any winnings are calculated.|Cantidad que se apuesta antes de calcular las ganancias.
Return|Cobro total|The amount paid back after settlement, including any returned stake. A winning 10 at 2.00 returns 20.|Cantidad recibida al liquidar la apuesta, incluido el importe devuelto. Un acierto de 10 a cuota 2,00 devuelve 20.
Net profit|Ganancia neta|Total returns minus stakes and applicable costs. A return of 20 on 10 earns 10 before fees.|Cobros menos importes apostados y costes aplicables. Cobrar 20 tras apostar 10 deja 10 antes de comisiones.
Bankroll|Fondo de apuestas|Money set aside for betting. The entire amount can be lost.|Dinero reservado para apuestas. Se puede perder la totalidad del fondo.
Unit|Unidad|A reference amount for tracking results. If one unit equals 10, a loss of 25 is −2.5 units.|Importe de referencia para registrar resultados. Si una unidad vale 10, perder 25 equivale a −2,5 unidades.
Bet slip|Boleto de apuesta|The record of selected outcomes, accepted prices and stake. A draft may still change before acceptance.|Registro de selecciones, cuotas aceptadas e importe. Un borrador puede cambiar antes de la confirmación.
Favorite|Favorito|The outcome with the shortest odds in a market. In a three-way market its implied chance can be below 50%.|Resultado con la cuota más baja. En un mercado de tres opciones su probabilidad implícita puede ser inferior al 50 %.
Underdog|Equipo o participante no favorito|A competitor priced as less likely to win than its opponent.|Participante cuya cuota indica una probabilidad de victoria menor que la de su rival.
#Prices and probability|Cuotas y probabilidad
Odds|Cuotas|Prices that determine the payout for a successful selection.|Precios que determinan el pago por una selección acertada.
Decimal odds|Cuotas decimales|Multiply the stake by this number for the total winning return. At 2.40, 10 returns 24.|Multiplica el importe por esta cifra para calcular el cobro total al acertar. A 2,40, apostar 10 devuelve 24.
American odds|Cuotas americanas|A positive price shows profit per 100 staked. A negative price shows the amount risked for 100 profit.|El signo positivo indica la ganancia por cada 100 apostados. El negativo indica cuánto se arriesga para ganar 100.
Fractional odds|Cuotas fraccionarias|A profit-to-stake ratio. At 5/2 a winning stake of 2 earns 5 plus the original 2.|Relación entre ganancia e importe. A 5/2, un acierto de 2 genera 5 más los 2 iniciales.
Even money|Cuota par|A price paying profit equal to the stake. Decimal 2.00, American +100 and fractional 1/1 are equivalent.|Cuota que paga una ganancia igual al importe apostado. Equivale a 2,00, +100 o 1/1.
Implied probability|Probabilidad implícita|The probability encoded by a price. Divide 100 by decimal odds for a percentage before margin adjustment.|Probabilidad expresada por la cuota. Divide 100 entre la cuota decimal para obtener el porcentaje antes de ajustar el margen.
Fair odds|Cuota justa|A theoretical zero-margin price for an estimated probability. A 40% estimate corresponds to 2.50.|Precio teórico sin margen para una probabilidad estimada. Un 40 % corresponde a 2,50.
Overround|Exceso de probabilidad|The sum of implied probabilities across all mutually exclusive outcomes minus 100%. A 106% total gives six percentage points.|Suma de probabilidades implícitas de todos los resultados excluyentes menos el 100 %. Un total de 106 % da seis puntos porcentuales.
Vig (juice)|Margen de la casa|The pricing cushion built into offered odds. Its size alone cannot tell you the operator’s realized profit.|Margen incorporado a las cuotas. Su tamaño por sí solo no revela el beneficio real del operador.
No-vig probability|Probabilidad sin margen|One estimate divides each implied probability by the market total. This assumes a proportional margin.|Una estimación divide cada probabilidad implícita entre la suma del mercado. Supone un margen proporcional.
Break-even rate|Tasa de equilibrio|The win percentage needed to cover losses at a fixed price with equal stakes and no refunds or fees.|Porcentaje de aciertos necesario para cubrir pérdidas con cuota e importe constantes, sin devoluciones ni comisiones.
Commission|Comisión|A fee charged under the operator’s terms, sometimes on net winnings in an exchange market.|Cargo definido por el operador que a veces se aplica a la ganancia neta de un mercado de intercambio.
#Markets and lines|Mercados y líneas
Moneyline|Ganador del partido|A market on who wins without a point handicap. Check whether overtime counts.|Mercado sobre quién gana sin hándicap de puntos. Comprueba si incluye prórroga.
Three-way (1X2)|Triple opción (1X2)|The three results are home win (1), draw (X) and away win (2) for the stated period.|Los tres resultados son victoria local (1), empate (X) y victoria visitante (2) durante el período indicado.
Double chance|Doble oportunidad|Two of three outcomes count as a win. For example, 1X covers a home win or draw.|Dos de los tres resultados dan acierto. Por ejemplo, 1X cubre victoria local o empate.
Draw no bet|Empate no válido|A draw in the specified period returns the stake. Otherwise the selected side must win.|Un empate en el período indicado devuelve el importe. En otro caso debe ganar el equipo elegido.
Point spread|Hándicap de puntos|A signed adjustment to the score. A side at −4.5 needs a win by at least five points.|Ajuste con signo al marcador. Un equipo con −4,5 necesita ganar por al menos cinco puntos.
Cover|Cubrir el hándicap|Finish ahead after applying the handicap. Losing by two covers +3.5.|Quedar por delante tras aplicar el hándicap. Perder por dos cubre un +3,5.
Pick’em (PK)|Hándicap cero|A spread of zero gives neither side a points advantage. A tie usually refunds a two-way spread.|Una línea de cero no concede ventaja en puntos. El empate suele devolver el importe en un mercado de dos opciones.
Asian handicap|Hándicap asiático|A two-sided handicap that can split a stake between adjacent lines. A −0.25 splits equally between 0 and −0.5.|Hándicap de dos opciones que puede repartir el importe entre líneas contiguas. El −0,25 se divide entre 0 y −0,5 a partes iguales.
Alternate line|Línea alternativa|A different threshold offered alongside the main spread or total, typically at a different price.|Umbral adicional al hándicap o total principal, normalmente con otra cuota.
Game total|Total del partido|A threshold for combined scoring by both sides over a defined period.|Umbral para la suma de la anotación de ambos equipos durante un período definido.
Over|Más de|The measured quantity must exceed the line. Three goals clear over 2.5.|La cifra debe superar la línea. Tres goles superan el umbral de 2,5.
Under|Menos de|The measured quantity must finish below the line. Seven runs fall under 7.5.|La cifra debe quedar por debajo de la línea. Siete carreras quedan por debajo de 7,5.
Team total|Total del equipo|A threshold for one team’s scoring regardless of its opponent’s score.|Umbral para la anotación de un solo equipo, independientemente del marcador rival.
Player prop|Apuesta especial de jugador|A market tied to an individual statistic or event, such as a player’s rebounds.|Mercado vinculado a una estadística o acción individual, como los rebotes de un jugador.
Futures (outright)|Apuesta a largo plazo|A market decided later in a competition, such as the eventual league champion.|Mercado que se resuelve más adelante en una competición, como el campeón de liga.
Correct score|Marcador exacto|A selection specifying both sides’ scores at the end of the stated period.|Selección que especifica la anotación de ambos equipos al final del período indicado.
#Tickets and settlement|Boletos y liquidación
Single|Apuesta simple|One selection settled independently of any other wager.|Una selección que se liquida de forma independiente.
Parlay (accumulator)|Apuesta combinada|Several selections on one ticket. A losing leg normally loses the whole combination.|Varias selecciones en un boleto. Un fallo normalmente hace perder toda la combinación.
Leg|Componente de una combinada|One selection within a multi-selection ticket. A three-leg ticket contains three selections.|Una selección dentro de una apuesta múltiple. Una combinada de tres incluye tres selecciones.
Same-game parlay|Combinada del mismo partido|Several outcomes from one event combined into one price. Their probabilities may be linked.|Varios resultados de un mismo evento reunidos en una cuota. Sus probabilidades pueden estar relacionadas.
Round robin|Apuesta de sistema|A collection of smaller combinations. Three selections paired two at a time create three doubles.|Conjunto de combinaciones menores. Tres selecciones agrupadas de dos en dos producen tres dobles.
Teaser|Combinada con hándicap ajustado|A combination with more favorable spreads or totals in exchange for a reduced payout under specified rules.|Combinada con hándicaps o totales más favorables a cambio de un pago menor según reglas concretas.
In-play betting|Apuestas en directo|Markets offered after an event begins. Displayed prices can change before acceptance.|Mercados ofrecidos tras comenzar el evento. Las cuotas pueden cambiar antes de la aceptación.
Settlement|Liquidación|The process of applying market rules and the recognized result to determine the payment.|Aplicación de las reglas del mercado y del resultado reconocido para determinar el pago.
Push|Empate con devolución|A tie against a whole-number line that refunds the stake in a standard two-way single.|Empate respecto a una línea entera que devuelve el importe en una apuesta simple estándar de dos opciones.
Void|Apuesta anulada|A selection canceled under the rules. A void single usually returns the stake, while a combination may be recalculated.|Selección cancelada según las reglas. En una simple suele devolverse el importe y en una combinada puede recalcularse la cuota.
Dead heat|Empate entre ganadores|Two or more competitors tie for a paid place. Settlement can reduce the portion of stake paid at full odds.|Dos o más participantes empatan en un puesto premiado. Puede reducirse la parte del importe que se paga a cuota completa.
Cash out|Cierre anticipado|An offer to settle before the final result for a stated amount that may be below the stake.|Oferta para liquidar antes del resultado final por una cifra que puede ser inferior al importe apostado.
#Movement and performance|Movimientos y rendimiento
Opening line|Línea de apertura|The first line posted by a particular operator for a market. Different operators may open at different times.|Primera línea publicada por una casa para un mercado. Cada operador puede abrir en un momento distinto.
Closing line|Línea de cierre|The final pregame line before a market closes for the start of play.|Última línea previa al partido antes del cierre del mercado por el inicio del juego.
Snapshot|Captura de cuotas|A price recorded at a specific moment. A daily sample can miss intervening changes.|Cuota registrada en un instante concreto. Una muestra diaria puede omitir cambios intermedios.
Line movement|Movimiento de línea|A change in the threshold, such as a total moving from 44 to 45.5.|Cambio del umbral, como un total que pasa de 44 a 45,5.
Price movement|Cambio de cuota|A payout change for the same selection, such as 1.90 becoming 1.85 at the same handicap.|Cambio del pago por la misma selección, como pasar de 1,90 a 1,85 con el mismo hándicap.
Closing line value (CLV)|Valor al cierre (CLV)|A comparison with the verified closing quote for equivalent terms. A last observed snapshot may precede the close.|Comparación con la cuota de cierre verificada en condiciones equivalentes. La última captura puede ser anterior al cierre.
Line shopping|Comparación de cuotas|Comparing operators for the same outcome, time period, line and settlement conditions.|Comparación entre operadores para el mismo resultado, período, línea y reglas de liquidación.
Handle|Volumen apostado|The total amount staked in a market. A single large ticket can account for much of the volume.|Importe total apostado en un mercado. Un solo boleto grande puede representar gran parte del volumen.
Ticket share|Porcentaje de boletos|The fraction of recorded tickets on a selection. Each ticket counts once regardless of amount.|Proporción de boletos registrados para una selección. Cada boleto cuenta una vez sin importar el importe.
Hold|Retención de la casa|The share of settled betting volume retained by an operator after payouts over a defined period.|Proporción del volumen liquidado que conserva el operador tras los pagos durante un período definido.
Win rate|Porcentaje de aciertos|Wins divided by wins plus losses when pushes are excluded. Six wins in ten decisions equal 60%.|Aciertos divididos entre aciertos más fallos al excluir devoluciones. Seis aciertos en diez decisiones equivalen al 60 %.
Return on stakes (ROI)|Rendimiento sobre lo apostado (ROI)|Net profit divided by total stakes under this convention. A 5-unit loss on 100 risked is −5%.|Ganancia neta dividida entre el importe total apostado según esta convención. Perder 5 unidades sobre 100 supone −5 %.
Drawdown|Caída desde el máximo|A decline from a prior peak. A balance falling from 100 to 80 represents a 20% drawdown.|Descenso desde un máximo anterior. Pasar de 100 a 80 representa una caída del 20 %.
#Research methods|Métodos de análisis
Expected value (EV)|Valor esperado (VE)|The sum of each possible net result multiplied by its estimated probability. Errors in the probabilities change the estimate.|Suma de cada resultado neto posible multiplicado por su probabilidad estimada. Los errores en las probabilidades alteran el cálculo.
Variance|Varianza|The average squared distance from the mean in a population. Larger values indicate more dispersed outcomes.|Promedio de las distancias al cuadrado respecto a la media de una población. Valores mayores indican más dispersión.
Standard deviation|Desviación estándar|The square root of variance, expressed in the original units, such as points.|Raíz cuadrada de la varianza, expresada en las unidades originales, como puntos.
Sample size|Tamaño de la muestra|The number of observations behind a figure. A five-game average uses five observations.|Número de observaciones que sustentan una cifra. Una media de cinco partidos usa cinco observaciones.
Median|Mediana|The middle value of sorted data, or the mean of the two middle values for an even count.|Valor central de los datos ordenados o promedio de los dos centrales si hay una cantidad par.
Outlier|Valor atípico|An observation far from the rest, such as one double-overtime score in a short series.|Observación muy alejada de las demás, como un partido con dos prórrogas en una serie corta.
Correlation|Correlación|A measure of association between variables. A shared cause can make two statistics move together.|Medida de asociación entre variables. Una causa común puede hacer que dos estadísticas cambien juntas.
Independent events|Sucesos independientes|Knowing that one occurred leaves the probability of the other unchanged.|Saber que uno ocurrió no modifica la probabilidad del otro.
Selection bias|Sesgo de selección|A distortion caused by which observations are included, such as reporting only winning months.|Distorsión provocada por la selección de datos, como informar solo de los meses con ganancias.
Backtesting|Prueba retrospectiva|Applying a fixed method to historical data using only information available at each decision time.|Aplicación de un método fijo a datos históricos usando solo información disponible en cada momento de decisión.
Overfitting|Sobreajuste|A model learns accidental patterns in old data that fail to carry over to new games.|Un modelo aprende patrones accidentales de datos anteriores que no se repiten en partidos nuevos.
Calibration|Calibración|Agreement between predicted probabilities and observed frequencies. Across many 60% forecasts, about 60% should occur.|Concordancia entre probabilidades previstas y frecuencias observadas. Entre muchos pronósticos del 60 %, debería cumplirse cerca del 60 %.
Strength of schedule (SOS)|Dificultad del calendario|An estimate of opponent quality over a set of games. Its formula depends on the rating system.|Estimación de la calidad de los rivales durante varios partidos. La fórmula depende del sistema de clasificación.
Head-to-head (H2H)|Enfrentamientos directos|Past meetings between the same opponents. Changes in rosters and venues can limit comparisons.|Partidos previos entre los mismos rivales. Los cambios de plantilla y sede pueden limitar la comparación.
Against the spread (ATS)|Registro frente al hándicap|A record of covers, failures to cover and pushes using a stated source for the lines.|Balance de hándicaps cubiertos, fallados y empatados según una fuente de líneas determinada.
#Basketball and American football|Baloncesto y fútbol americano
Possession|Posesión|A stretch of offensive control. In basketball an offensive rebound usually continues the same possession.|Período de control ofensivo. En baloncesto un rebote ofensivo suele prolongar la misma posesión.
Pace|Ritmo de juego|Estimated basketball possessions per standard game length. The NBA uses 48 minutes and college comparisons often use 40.|Posesiones estimadas de baloncesto por duración reglamentaria. La NBA usa 48 minutos y las comparaciones universitarias suelen usar 40.
Offensive rating|Eficiencia ofensiva|Team points scored per 100 possessions in basketball.|Puntos que anota un equipo por cada 100 posesiones en baloncesto.
Defensive rating|Eficiencia defensiva|Team points allowed per 100 possessions. Lower figures indicate fewer points conceded at equal pace.|Puntos recibidos por cada 100 posesiones. Una cifra menor indica menos puntos concedidos a igual ritmo.
Net rating|Eficiencia neta|Offensive rating minus defensive rating. Scoring 115 and allowing 110 per 100 possessions gives +5.|Eficiencia ofensiva menos defensiva. Anotar 115 y recibir 110 por cada 100 posesiones da +5.
Effective field goal percentage (eFG%)|Porcentaje efectivo de tiro (eFG%)|Field goals made plus half the made threes, divided by field goal attempts. This accounts for the extra point on threes.|Tiros de campo anotados más la mitad de los triples anotados, dividido entre los intentos de campo. Así se reconoce el punto adicional del triple.
Back-to-back|Partidos en días consecutivos|Two games on consecutive days. Travel between them can change how much rest is available.|Dos partidos en días seguidos. Los viajes entre ambos pueden alterar el descanso disponible.
Drive|Serie ofensiva|A sequence of American football plays during one team’s possession, ending for example in a punt or score.|Secuencia de jugadas durante una posesión de fútbol americano que puede terminar con una patada de despeje o una anotación.
Yards per play|Yardas por jugada|Offensive yards divided by offensive plays. Check how the data source handles sacks.|Yardas ofensivas divididas entre jugadas ofensivas. Comprueba cómo contabiliza la fuente las capturas del mariscal.
Red zone|Zona roja|The portion of the field from the opponent’s 20-yard line to its goal line.|Parte del campo que va desde la yarda 20 del rival hasta su línea de gol.
Turnover margin|Diferencia de pérdidas y recuperaciones|In American football, takeaways minus giveaways. Three takeaways and one giveaway produce +2.|En fútbol americano, balones recuperados menos perdidos. Tres recuperaciones y una pérdida dan +2.
Expected points added (EPA)|Puntos esperados añadidos (EPA)|The change in expected points attributable to a play, accounting for scoring and field situation.|Cambio en los puntos esperados atribuible a una jugada, considerando la anotación y la situación de campo.
#Baseball and ice hockey|Béisbol y hockey sobre hielo
Run line|Hándicap de carreras|A baseball spread expressed in runs, often 1.5. A team at −1.5 must win by at least two.|Hándicap de béisbol expresado en carreras, a menudo 1,5. Con −1,5 el equipo debe ganar por dos o más.
First five innings (F5)|Primeras cinco entradas|A baseball market limited to the first five innings. Rain and incomplete innings may affect settlement.|Mercado de béisbol limitado a las primeras cinco entradas. La lluvia y las entradas incompletas pueden afectar la liquidación.
Earned run average (ERA)|Promedio de carreras limpias (ERA)|Earned runs allowed times nine divided by innings pitched in a nine-inning context.|Carreras limpias permitidas multiplicadas por nueve y divididas entre entradas lanzadas en el formato de nueve entradas.
WHIP|WHIP|Walks plus hits allowed divided by innings pitched. A pitcher allowing six hits and two walks in eight innings has a 1.00 WHIP.|Bases por bolas más hits permitidos, divididos entre entradas lanzadas. Seis hits y dos bases por bolas en ocho entradas dan 1,00.
On-base plus slugging (OPS)|Porcentaje de embasado más slugging (OPS)|The sum of on-base percentage and slugging percentage. It combines reaching base and hitting for power.|Suma del porcentaje de embasado y el porcentaje de slugging. Combina la capacidad de llegar a base y el poder de bateo.
Bullpen|Cuerpo de relevistas|The relief pitchers available after or in place of the starter. Recent workload can affect availability.|Lanzadores que pueden sustituir al abridor. La carga reciente puede afectar su disponibilidad.
Puck line|Hándicap de goles en hockey|A hockey spread measured in goals. A +1.5 selection covers a one-goal loss.|Hándicap de hockey expresado en goles. Un +1,5 cubre una derrota por un gol.
Power play|Superioridad numérica|A hockey situation where a penalty gives one team more skaters than its opponent.|Situación de hockey en la que una sanción deja a un equipo con más patinadores que el rival.
Penalty kill|Defensa en inferioridad numérica|The effort to prevent scoring while short-handed because of a penalty.|Acción defensiva para evitar goles con menos patinadores debido a una sanción.
Save percentage (SV%)|Porcentaje de paradas (SV%)|Saves divided by shots on goal faced. Stopping 27 of 30 gives 90%.|Paradas divididas entre tiros a portería recibidos. Detener 27 de 30 equivale al 90 %.
Empty-net goal|Gol a portería vacía|A goal scored while the defending goalie is off the ice, often late in a close game.|Gol anotado cuando el portero rival está fuera del hielo, a menudo al final de un partido ajustado.
#Soccer and tennis|Fútbol y tenis
Both teams to score (BTTS)|Ambos equipos marcan|A yes or no market on whether each team scores at least once in the stated period.|Mercado de sí o no sobre si cada equipo marca al menos una vez en el período indicado.
Expected goals (xG)|Goles esperados (xG)|The sum of estimated scoring probabilities for shots. Chances rated 0.3 and 0.2 add up to 0.5 xG.|Suma de probabilidades de gol estimadas para los tiros. Ocasiones de 0,3 y 0,2 suman 0,5 xG.
Clean sheet|Portería a cero|A team finishes the relevant period without conceding a goal. A 0–0 gives both sides a clean sheet.|Un equipo termina el período sin recibir goles. Con un 0–0 ambos mantienen la portería a cero.
Stoppage time|Tiempo añadido|Minutes added by the referee to compensate for delays within a half. They usually count in regulation markets.|Minutos que añade el árbitro por interrupciones de una parte. Suelen contar en los mercados de tiempo reglamentario.
Extra time|Prórroga|Additional periods used to resolve some tied matches after regulation. Standard soccer 1X2 usually excludes them.|Períodos adicionales para resolver ciertos empates tras el tiempo reglamentario. El 1X2 habitual suele excluirlos.
To qualify|Clasificarse|A market on which side advances, potentially including extra time, penalties or the aggregate score.|Mercado sobre qué equipo pasa de ronda que puede incluir prórroga, penaltis o marcador global.
Break of serve|Quiebre de servicio|A tennis game won by the receiving player or pair.|Juego de tenis ganado por quien recibe el saque, ya sea un jugador o una pareja.
Hold of serve|Conservación del servicio|A game won by the server. Holding eight of ten service games gives an 80% hold rate.|Juego ganado por quien saca. Conservar ocho de diez juegos de saque equivale al 80 %.
Tiebreak|Desempate|A points-based game used at a specified tied score. Target points depend on the tournament format.|Juego por puntos que resuelve un empate concreto. El objetivo de puntos depende del formato del torneo.
Game handicap|Hándicap de juegos|A tennis spread based on games won. A player can win the match while winning fewer games overall.|Hándicap de tenis basado en juegos ganados. Se puede ganar el partido con menos juegos totales que el rival.
Retirement|Retirada|A player stops after the match starts. Market settlement depends on the operator’s rules and how much was played.|Un jugador abandona tras empezar el partido. La liquidación depende de las reglas de la casa y de cuánto se jugó.
Walkover|Victoria por incomparecencia|A player advances without the match starting because the opponent cannot compete.|Un jugador avanza sin que empiece el partido porque el rival no puede competir."""

def key(s):
    return unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()

def render(site):
    rows=[]
    topics=[]
    for line in DATA.splitlines():
        if line.startswith('#'):
            topics.append(line[1:].split('|'))
            continue
        en,es,a,b=line.split('|')
        slug=re.sub('[^a-z0-9]+','-',key(en)).strip('-')
        rows.append((slug,[en,es],[a,b],len(topics)))
    assert len(set(x[0] for x in rows))==len(rows)>=101
    routes=['/glossary.html','/glosario.html']
    for i,lang in enumerate(('en','es')):
        def t(a,b):return b if i else a
        url=site.base+routes[i]
        site.urls.add(url)
        src=Path(t('nba.html','futbol-xg.html')).read_text()
        header=site.absolute(src[src.index('<body>'):src.index('<main>')])
        if not i:header=site.nav(header)
        foot=site.absolute(src[src.index('<footer>'):])
        title=t('Sports betting glossary','Glosario de apuestas deportivas')
        n=len(rows)
        desc=t(f'Explore {n} betting terms in English and Spanish. Look up odds, spreads, settlement rules and statistics across six sports, with examples.',f'Consulta {n} términos de apuestas en español e inglés. Encuentra cuotas, hándicaps, reglas de liquidación y estadísticas de seis deportes con ejemplos.')
        terms=[]
        cards=[]
        letters={}
        for slug,names,defs,num in sorted(rows,key=lambda row:key(row[1][i])):
            name,other=names[i],names[1-i]
            initial=key(name)[0].upper()
            letters.setdefault(initial,slug)
            entry={'@type':'DefinedTerm','@id':url+'#'+slug,'url':url+'#'+slug,'name':name,'description':defs[i],'inDefinedTermSet':{'@id':url+'#terms'}}
            if other!=name:entry['alternateName']=other
            terms.append(entry)
            cards.append(f'''<article id="{slug}" data-topic="{num}"><small>{h(topics[num-1][i])}</small>
<h2><a href="#{slug}">{h(name)} <span aria-hidden="true">#</span></a></h2><p>{h(defs[i])}</p>
<a class="other" hreflang="{t('es','en')}" href="{routes[1-i]}#{slug}">{t('ES','EN')} · {h(other)} ↗</a></article>''')
        ld=json.dumps({'@context':'https://schema.org','@type':'DefinedTermSet','@id':url+'#terms','url':url,'name':title,'description':desc,'inLanguage':lang,'hasDefinedTerm':terms}).replace('<',r'\u003c')
        alt=''.join(f'<link rel="alternate" hreflang="{l}" href="{site.base+routes[k]}">' for k,l in [(0,'en'),(1,'es'),(0,'x-default')])
        alphabet=''.join(f'<a href="#{v}">{k}</a>' for k,v in letters.items())
        opts=''.join(f'<option value="{j}">{h(topic[i])}</option>' for j,topic in enumerate(topics,1))
        learn=t('/learn.html','/aprender.html')
        links=t('Learn','Aprender')
        body=f'''<div class="flex"><a href="{learn}">← {links}</a><a id="language" href="{routes[1-i]}">{t('Español','English')} ↗</a></div>
<small>WINNING4U &nbsp; / &nbsp; {n} {t('TERMS','TÉRMINOS')}</small><h1>{title}</h1>
<p>{t('Search in either language. Select a heading to link directly to its definition. Settlement rules vary by operator and competition.','Busca en cualquiera de los dos idiomas. Selecciona un título para enlazar su definición. Las reglas de liquidación varían según la casa y la competición.')}</p>
<div id="feature" hidden><small>{t('TERM OF THE DAY','TÉRMINO DEL DÍA')}</small> <a id="featured"></a></div>
<div id="controls" hidden><label>{t('Search','Buscar')}<input type="search" id="query" placeholder="Spread, hándicap, xG…"></label>
<label>{t('Topic','Tema')}<select id="topics"><option value="">{t('All topics','Todos los temas')}</option>{opts}</select></label>
<button id="reset">{t('Clear','Limpiar')}</button><output aria-live="polite" id="count"></output></div>
<div class="alphabet">{alphabet}</div><div class="entries">{''.join(cards)}</div>
<aside><a href="#top">↑ {t('Back to search','Volver a la búsqueda')}</a> · <a href="{learn}">{t('Practice with worked examples','Practica con ejemplos resueltos')}</a></aside>'''
        (site.out/routes[i][1:]).write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | Winning4U Picks</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{url}">{alt}<meta property="og:title" content="{title}"><meta property="og:url" content="{url}"><meta property="og:description" content="{desc}">
<link rel="stylesheet" href="/assets/site.css"><style>{site.consent}{STYLE}</style><script type="application/ld+json">{ld}</script><script defer src="/analytics.js"></script></head>{header}<main id="top">{body}</main><script>{SCRIPT}</script>{foot}''')

STYLE="""
#top{padding:30px 0;overflow-wrap:anywhere}#top .flex{margin-bottom:32px}#top h1{font-size:clamp(42px,7vw,86px);margin:12px 0}#top p{max-width:76ch;color:#d2dce0;line-height:1.6}
#top a{color:var(--lime)}#top a:hover{text-decoration:underline}#top [hidden]{display:none!important}
#feature{background:#1b2827;border-left:4px solid var(--lime);padding:16px;margin:22px 0}#feature a{font-weight:bold;margin-left:12px}
#controls,.alphabet{display:flex;flex-wrap:wrap;align-items:end;gap:12px}#controls label{flex:1 1 255px;min-width:0;font-size:15px}
#controls :is(input,select,button){display:block;width:100%;font-size:16px;background:#162024;color:white;border:1px solid #536369;border-radius:8px;padding:12px;margin-top:5px;height:50px}
#controls button{width:auto;background:var(--lime);color:#0b1013;cursor:pointer}#count{padding:10px}
.alphabet{gap:5px;margin:20px 0}.alphabet a{padding:6px 11px;border:1px solid #354348;border-radius:6px}
#top .entries{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(335px,100%),1fr));gap:16px}
#top article{display:flex;flex-direction:column;scroll-margin:20px;background:#131d22;border:1px solid #304149;border-radius:14px;padding:22px}
#top article:target{border-color:var(--lime);background:#20312a}#top h2{font-size:31px;line-height:1;margin:14px 0 0}#top h2 a{color:white}#top h2 span{color:#839599}
#top .other{margin-top:auto;font-size:15px}#top aside{margin:28px 0}
"""
SCRIPT=r"""
(()=>{
const el=id=>document.getElementById(id), q=el('query'),topic=el('topics'),cards=[...document.querySelectorAll('.entries article')];
const fold=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const index=cards.map(a=>fold(a.textContent));
const day=[...cards].sort((a,b)=>a.id.localeCompare(b.id,'en'))[Math.floor(Date.now()/86400000)%cards.length];
el('featured').href='#'+day.id;el('featured').textContent=day.querySelector('h2 a').firstChild.textContent;
el('feature').hidden=el('controls').hidden=false;
function filter(){
 const words=fold(q.value).split(' ');let n=0;
 cards.forEach((c,i)=>{c.hidden=!!(topic.value&&topic.value!==c.dataset.topic)||!words.every(w=>index[i].includes(w));if(!c.hidden)n++});
 el('count').textContent=n?n+' / '+cards.length:(document.documentElement.lang==='es'?'Sin resultados':'No results');
 document.querySelector('.alphabet').hidden=!!(q.value||topic.value);
}
function clear(){q.value=topic.value='';filter()}
function focusTerm(){
 const target=el(location.hash.slice(1));
 el('language').hash=target?.matches('article')?location.hash:'';
 if(target?.hidden){clear();target.scrollIntoView()}
}
el('reset').onclick=()=>{clear();q.focus()};q.oninput=topic.onchange=filter;
el('featured').onclick=clear;window.addEventListener('hashchange',focusTerm);filter();focusTerm();
})();
"""
