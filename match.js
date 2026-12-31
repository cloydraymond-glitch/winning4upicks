(()=>{
const root=document.querySelector('#match'),q=s=>root.querySelector(s),es=document.documentElement.lang==='es',t=(a,b)=>es?b:a;
const db=JSON.parse(document.querySelector('#history-data').textContent),all=Object.values(db.games||{}).sort((a,b)=>b[0].localeCompare(a[0]));
const conf=JSON.parse(root.dataset.groups),comp=q('.competition'),a=q('.sideA'),b=q('.sideB'),out=q('.results'),size=q('.window');
const options=(s,items)=>s.replaceChildren(...items.map(x=>new Option(x,x)));
options(comp,[...new Set(Object.values(conf))]);
const num=x=>x.toLocaleString(es?'es':'en',{maximumFractionDigits:2});
function line(parent,...values){
 const row=document.createElement('div');row.className='statline';
 for(const v of values){const el=document.createElement('span');el.textContent=v;row.append(el)}
 parent.append(row)
}
let data;
function changes(){
 data=all.filter(x=>x[1]===comp.value);
 const names=[...new Set(data.flatMap(x=>x.slice(2,4)))].sort((x,y)=>x.localeCompare(y));
 options(a,names);options(b,names);
 if(names.length>1)b.selectedIndex=1;
 q('.choices').hidden=names.length<2;
 const checks=Object.entries(db.checks||{}).filter(([k])=>conf[k]===comp.value).map(x=>x[1]).sort();
 q('.checked').textContent=checks.length?t('Last check · ','Última consulta · ')+checks.at(-1).slice(0,16).replace('T',' ')+' UTC':'';
 draw()
}
function draw(){
 out.replaceChildren();
 if(!data.length){out.textContent=t('No completed results collected here yet. See the game center above for available reports.','Aún no hay resultados recopilados. Consulta el centro deportivo.');return}
 if(a.value===b.value){out.textContent=t('Choose two different opponents.','Elige dos rivales distintos.');return}
 const n=+size.value,ten=['ATP','WTA'].includes(comp.value);
 const by=name=>data.filter(g=>g[2]===name||g[3]===name).map(([date,_,home,away,d,total])=>({date,opp:home===name?away:home,m:home===name?d:-d,total}));
 const A=by(a.value),B=by(b.value);
 const record=r=>[r.filter(g=>g.m>0).length,r.filter(g=>g.m<0).length,r.filter(g=>!g.m).length].join('–');
 const avg=(r,fn)=>r.length?num(r.reduce((s,g)=>s+fn(g),0)/r.length):'—';
 const form=r=>r.slice(0,n).map(g=>g.m>0?t('W','G'):g.m<0?t('L','P'):t('D','E')).join(' ');
 const stat=(title,fn)=>line(out,fn(A),title,fn(B));
 line(out,a.value,comp.value,b.value);
 stat(t('Games in archive','Partidos'),r=>r.length);
 stat(t('Wins / Losses / Ties','G / P / E'),record);
 stat(t('Newest first','Más reciente primero'),form);
 stat(t('Recent record','Balance reciente'),r=>record(r.slice(0,n)));
 if(!ten){
 stat(t('Avg. scored','Media a favor'),r=>avg(r.slice(0,n),g=>(g.total+g.m)/2));
 stat(t('Avg. allowed','Media en contra'),r=>avg(r.slice(0,n),g=>(g.total-g.m)/2));
 stat(t('Avg. margin','Margen medio'),r=>avg(r.slice(0,n),g=>g.m));
 stat(t('Prior window margin','Margen anterior'),r=>r.length<2*n?'—':avg(r.slice(n,2*n),g=>g.m))
 }else stat(t('Recent win rate','Victorias recientes'),r=>num(100*r.slice(0,n).filter(g=>g.m>0).length/Math.min(n,r.length))+'%');
 const h=A.filter(g=>g.opp===b.value);
 const title=document.createElement('h3');title.textContent=t('Head to head','Cara a cara');out.append(title);
 if(!h.length){out.append(t('No meetings in this archive. Earlier meetings may exist.','Sin enfrentamientos en el archivo. Puede haber encuentros anteriores.'));return}
 line(out,record(h),t('All meetings','Todos'),record(h.map(g=>({m:-g.m}))));
 for(const g of h.slice(0,10))line(out,ten?(g.m>0?'✓':'—'):(g.total+g.m)/2,g.date.slice(0,10),(ten?(g.m<0?'✓':'—'):(g.total-g.m)/2))
}
comp.onchange=changes;a.onchange=b.onchange=size.onchange=draw;changes()
})();
