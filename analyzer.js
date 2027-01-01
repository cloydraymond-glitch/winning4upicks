(() => {
  const el = id => document.getElementById(id);
  const es = document.documentElement.lang === 'es', t=(a,b)=>es?b:a;
  const data=JSON.parse(el('archive').textContent);
  const [sport,league,period,A,B,report]=['sport','league','period','sideA','sideB','report'].map(el);
  const dash='—', fmt=x=>x.toFixed(2).replace('.',t('.',','));
  const avg=(games,value)=>games.reduce((s,g)=>s+value(g),0)/games.length;
  const tally=values=>values.length?[1,-1,0].map(v=>values.filter(x=>Math.sign(x)===v).length).join('–'):dash;
  const record=games=>tally(games.map(g=>g[3]));
  const outcome=g=>g[3]>0?t('W','G'):g[3]<0?t('L','P'):t('T','E');
  const node=(tag,text)=>{const v=document.createElement(tag);v.textContent=text??'';return v};
  function table(headers,rows){
    const result=node('table'),head=result.createTHead().insertRow(),body=result.createTBody();
    headers.forEach(v=>{const cell=node('th',v);cell.scope='col';head.append(cell)});
    rows.forEach(row=>{
      const tr=body.insertRow(),first=node('th',row[0]);first.scope='row';tr.append(first);
      row.slice(1).forEach(v=>tr.append(node('td',v)));
    });
    return result;
  }
  function draw(){
    const k=sport.value,ten=k==='tennis',comp=data[k][league.value],teams=comp.teams;
    const n=Number(period.value);
    report.replaceChildren();
    el('tr').href=(es?'/tendencias-':'/trends-')+k+'.html';
    el('pr').href=(es?'/clasificaciones-':'/power-rankings-')+k+'.html';
    const empty=!A.value||!B.value;
    el('pair').hidden=empty;el('share').hidden=empty;
    const hash=new URLSearchParams({sport:k,league:league.value,n,a:A.value,b:B.value}).toString();
    history.replaceState(null,'','#'+hash);
    el('langLink').hash=hash;el('share').href=location.href;
    if(empty){
      el('status').textContent=t('No pair available yet. Select another competition or sport.','Todavía no hay dos participantes disponibles. Elige otra competición o deporte.');
      return;
    }
    const names=[A.value,B.value],pair=names.map(name=>teams[name]),samples=pair.map(team=>team.g.slice(0,n));
    el('status').textContent=league.value+' · '+comp.count+t(' recorded finals · Latest start ',' resultados registrados · Último inicio ')+comp.latest+' UTC';
    const rows=[];
    function add(label,fn){rows.push([label,...samples.map((g,i)=>fn(g,pair[i]))])}
    add(t('Sample size','Muestra'),g=>g.length);
    add(t('Latest start (UTC)','Último inicio (UTC)'),g=>g[0][0].slice(0,10));
    add(t('Wins–losses–ties','Victorias–derrotas–empates'),record);
    add(t('Form · newest first','Forma · más reciente primero'),g=>g.map(outcome).join(' '));
    add(t('Recorded streak','Racha registrada'),g=>{
      const first=outcome(g[0]);let count=1;
      while(count<g.length&&outcome(g[count])===first)count++;
      return first+' × '+count;
    });
    add(t('Power rank · 90 days','Puesto · 90 días'),(_,p)=>p.rank?'#'+p.rank:dash);
    add(t('Power score','Índice de fuerza'),(_,p)=>p.power==null?dash:fmt(p.power)+(p.rank?'':t(' (provisional)',' (provisional)')));
    if(!ten){
      add(t('Scored / game','A favor / partido'),g=>fmt(avg(g,x=>x[4])));
      add(t('Allowed / game','En contra / partido'),g=>fmt(avg(g,x=>x[4]-x[3])));
      add(t('Average margin','Margen medio'),g=>fmt(avg(g,x=>x[3])));
      add(t('Scoring change vs prior '+n,'Cambio de anotación frente a los '+n+' anteriores'),(g,p)=>{
        if(p.g.length<2*n)return dash;
        const diff=avg(g,x=>x[4])-avg(p.g.slice(n,2*n),x=>x[4]);
        return (diff>0?'+':'')+fmt(diff);
      });
      add(t('Home','Local'),g=>record(g.filter(x=>x[2])));
      add(t('Away','Visitante'),g=>record(g.filter(x=>!x[2])));
      add('ATS',g=>tally(g.map(x=>x[5]).filter(x=>x!=null)));
      add(t('Over–under–push','Más–menos–empate'),g=>tally(g.map(x=>x[6]).filter(x=>x!=null)));
    }
    report.append(table([t('Measure','Indicador'),...names],rows));
    const meetings=pair[0].g.filter(x=>x[1]===B.value);
    report.append(node('h2',t('Head-to-head','Enfrentamientos directos')+' · '+meetings.length));
    if(meetings.length){
      report.append(node('p',A.value+' · '+record(meetings)));
      report.append(table(['UTC',...names],meetings.map(g=>[g[0].replace('T',' '),ten?outcome(g):g[4],ten?outcome([0,0,0,-g[3]]):g[4]-g[3]])));
    } else report.append(node('p',t('No meetings in the saved results.','No hay duelos en los resultados guardados.')));
    samples.forEach((games,i)=>{
      const box=node('details');
      box.append(node('summary',names[i]+t(' · Game log',' · Historial')),table(['UTC',t('Opponent','Rival'),t('Result','Resultado')],games.map(g=>[g[0].slice(0,10),g[1],outcome(g)+(ten?'':' · '+g[4]+'–'+(g[4]-g[3]))])));
      report.append(box);
    });
  }
  function select(field,values,wanted){
    field.replaceChildren(...values.map(v=>new Option(v,v)));
    if(values.includes(wanted))field.value=wanted;
  }
  function teams(a,b){
    const comp=data[sport.value][league.value],names=Object.keys(comp.teams);
    const first=names.slice().sort((x,y)=>comp.teams[y].g.length-comp.teams[x].g.length)[0];
    select(A,names,names.includes(a)?a:first);
    select(B,names.filter(v=>v!==A.value),b||comp.teams[A.value]?.g[0][1]);
    draw();
  }
  function init(){
    const p=new URLSearchParams(location.hash.slice(1));
    sport.value=Object.hasOwn(data,p.get('sport'))?p.get('sport'):'nba';
    period.value=['5','10','20'].includes(p.get('n'))?p.get('n'):'5';
    leagues(p.get('league'),p.get('a'),p.get('b'));
  }
  function leagues(wanted,a,b){
    const all=data[sport.value],names=Object.keys(all);
    select(league,names,names.includes(wanted)?wanted:names.find(l=>all[l].count));
    teams(a,b);
  }
  sport.onchange=()=>leagues();
  league.onchange=()=>teams();
  A.onchange=()=>teams(A.value,B.value);
  B.onchange=period.onchange=draw;
  el('swap').onclick=()=>teams(B.value,A.value);
  window.addEventListener('hashchange',init);
  init();el('controls').hidden=false;
})();
