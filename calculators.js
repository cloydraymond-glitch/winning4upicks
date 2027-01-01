(() => {
  const el = id => document.getElementById(id);
  const form = el('math'), group = el('inputs'), out = el('answer');
  const id = Number(form.dataset.tool), es = document.documentElement.lang === 'es';
  const t = (en, sp) => es ? sp : en;
  const original = group.innerHTML, first = id === 1 ? 1 : 0;
  const fmt = n => {
    if (!Number.isFinite(n) || Math.abs(n)>Number.MAX_SAFE_INTEGER) throw Error(t('Result too large.','Resultado demasiado grande.'));
    return new Intl.NumberFormat(es?'es-ES':'en-US',{useGrouping:false,maximumFractionDigits:Math.abs(n)<0.01?8:4}).format(n);
  };
  const pct = x => fmt(x)+'%';
  const num = /^(?:\d+(?:\.\d+)?|\.\d+)$/;
  function odds(x) {
    let d;
    if (/^[+-]\d+$/.test(x) && Math.abs(+x)>=100)
      d = x[0]==='+' ? 1+(+x)/100 : 1-100/(+x);
    else if (/^\d+\s*\/\s*\d+$/.test(x)){
      const [a,b]=x.split('/').map(Number);
      d=1+a/b;
    } else if (num.test(x)) d=Number(x);
    if (!(d>1 && d<=1e6)) throw Error(t('Use decimal odds above 1, signed American odds such as −110, or a fraction such as 3/2.','Usa cuotas decimales mayores que 1, americanas con signo como −110 o fracciones como 3/2.'));
    return d;
  }
  function compute(){
    out.replaceChildren();out.className='';
    const fields=[...group.querySelectorAll('input')];
    const x=fields.map(f=>f.value.trim().replace('−','-').replace(',','.'));
    function value(k,zero=false){
      if (!num.test(x[k]) || +x[k]>1e12 || (!zero && +x[k]===0))
        throw Error(fields[k].parentElement.firstChild.textContent+' — '+(zero?t('enter a nonnegative number.','introduce un número no negativo.'):t('enter a positive number.','introduce un número positivo.')));
      return +x[k];
    }
    function line(label,s){
      const row=document.createElement('div'),b=document.createElement('b');
      b.textContent=s;row.append(label,b);out.append(row);
    }
    const dec=t('Decimal odds','Cuota decimal');
    try {
      if(id===0){
        const d=odds(x[0]);
        line(t('Implied probability','Probabilidad implícita'),pct(100/d));
        line(dec,fmt(d));
      } else if(id===1){
        const stake=value(0), d=x.slice(1).map(odds).reduce((a,b)=>a*b,1);
        line(t('Total return if all win','Cobro si todas aciertan'),fmt(stake*d));
        line(t('Net profit if all win','Ganancia neta si todas aciertan'),fmt(stake*(d-1)));
        line(t('Combined decimal odds','Cuota decimal combinada'),fmt(d));
        line(t('Net result if one loses','Saldo si una falla'),fmt(-stake));
      } else if(id===2){
        const stake=value(0),d=odds(x[1]),p=value(2,true);
        if(p>100) throw Error(t('Probability must be between 0 and 100%.','La probabilidad debe estar entre 0 y 100 %.'));
        const rate=(p*d-100);
        line(t('Expected net amount','Valor neto esperado'),fmt(stake*rate/100));
        line(t('Expected ROI','Rendimiento esperado'),pct(rate));
        line(t('Break-even rate','Umbral de equilibrio'),pct(100/d));
      } else if(id===3){
        const probs=x.map(v=>1/odds(v)),sum=probs.reduce((a,b)=>a+b,0);
        line(t('Overround (percentage points)','Exceso (puntos porcentuales)'),fmt((sum-1)*100));
        probs.forEach((p,k)=>line(t('Outcome ','Resultado ')+(k+1)+t(' · adjusted probability / fair odds',' · probabilidad ajustada / cuota justa'),pct(100*p/sum)+' / '+fmt(sum/p)));
      } else if(id===4){
        const d=odds(x[0]),n=value(1);
        if(!Number.isInteger(n)||n>1e7)throw Error(t('Enter 1 to 10 million whole decisions.','Introduce un número entero entre 1 y 10 millones.'));
        const raw=n/d;
        const wins=Math.ceil(raw-Number.EPSILON*raw*2);
        line(t('Break-even rate','Tasa de equilibrio'),pct(100/d));
        line(t('Minimum wins to avoid a loss','Aciertos mínimos para evitar pérdidas'),wins+' / '+n);
      } else if(id===5){
        const stake=value(0),net=value(1,true)-stake-value(2,true),unit=value(3);
        line('ROI',pct(100*net/stake));
        line(t('Net result','Saldo neto'),fmt(net));
        line(t('Units won or lost','Unidades ganadas o perdidas'),fmt(net/unit));
      } else {
        const a=odds(x[0]),b=odds(x[1]);
        line(t('Price CLV','CLV de precio'),pct(100*(a/b-1)));
        line(t('Earlier implied probability','Probabilidad implícita anterior'),pct(100/a));
        line(t('Closing implied probability','Probabilidad implícita al cierre'),pct(100/b));
      }
    } catch(e){out.className='error';out.textContent=e.message;}
  }
  function update(){
    if(el('add')){
      const n=group.children.length-first;
      el('add').disabled=n>=12;
      el('remove').disabled=n<=2;
    }
    compute();
  }
  if(el('add')){
    el('add').onclick=()=>{
      const label=document.createElement('label'),input=document.createElement('input');
      input.type='text';input.autocomplete='off';
      label.append((id===1?t('Leg ','Selección '):t('Outcome ','Resultado '))+(group.children.length-first+1),input);
      group.append(label);input.focus();update();
    };
    el('remove').onclick=()=>{group.lastElementChild.remove();update()};
  }
  form.onreset=e=>{e.preventDefault();group.innerHTML=original;update()};
  form.onsubmit=e=>{e.preventDefault();compute()};
  form.oninput=compute;form.hidden=false;update();
})();
