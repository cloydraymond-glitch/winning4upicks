const $=id=>document.getElementById(id);
if($('range')){
 const update=()=>{let x=+$('range').value;
 $('price').textContent='−'+x;
 $('rate').textContent=(100*x/(100+x)).toFixed(2)+'%';
 $('ring').setAttribute('stroke-dasharray',100*x/(100+x)+' 100')};
 $('range').oninput=update;update();
}
if($('calc'))$('calc').onsubmit=e=>{
 e.preventDefault();
 let a=Number($('number').value),type=$('type').value,
 d=type==='decimal'?a:Math.abs(a)<100?0:a>0?1+a/100:1-100/a;
 $('out').textContent=!Number.isFinite(d)||d<=1?'Enter decimal odds above 1 or American odds of −100 or lower or +100 or higher.':
 'Decimal '+d.toFixed(4)+' · American '+(d>=2?'+'+Math.round((d-1)*100):Math.round(-100/(d-1)))+' · Implied '+(100/d).toFixed(2)+'%';
};
