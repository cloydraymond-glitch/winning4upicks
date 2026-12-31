(() => {
 const form=document.querySelector('#experiment'),es=document.documentElement.lang==='es',soc=form.dataset.sport==='soccer';
 const pct=v=>v.toLocaleString(es?'es-ES':'en-US',{style:'percent',maximumFractionDigits:1,minimumFractionDigits:1});
 function update(){
  const [a,b]=[...form.querySelectorAll('input')].map(el=>+el.value);
  const calc=n=>soc?1-(1-1/n)**n:.4+.4*n/100;
  [a,b].forEach((n,i)=>{
    const row=form.querySelectorAll('.scenario')[i];
    row.querySelector('output').textContent=soc?n+(es?' tiros':' shots'):n+'%';
    row.querySelector('strong').textContent=pct(calc(n));
    row.querySelector('.bar').style.width=100*calc(n)+'%';
  });
  document.querySelector('#gap').textContent=(100*Math.abs(calc(a)-calc(b))).toLocaleString(es?'es-ES':'en-US',{maximumFractionDigits:2})+(es?' puntos porcentuales de diferencia':' percentage points apart');
 }
 form.oninput=update;
 form.onreset=()=>requestAnimationFrame(update);
 form.onchange=()=>{if(typeof window.gtag==='function')window.gtag('event','calculator_use',{tool_name:soc?'shot_comparison':'surface_mix'})};
 update();
})();
