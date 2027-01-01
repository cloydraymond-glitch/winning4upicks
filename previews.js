(()=>{
const root=document.querySelector('#pre'),es=document.documentElement.lang==='es';
const formatter=new Intl.DateTimeFormat(document.documentElement.lang,{dateStyle:'medium',timeStyle:'short'});
const zone=formatter.resolvedOptions().timeZone;
for(const el of root.querySelectorAll('time'))el.textContent=formatter.format(new Date(el.dateTime))+' · '+zone+' / '+el.textContent;
function refresh(){
 let total=0;
 for(const section of root.querySelectorAll('section')){
  let count=0;
  for(const a of section.querySelectorAll('[data-event]')){
   a.hidden=Date.parse(a.dataset.event)<=Date.now();
   if(!a.hidden)count++;
  }
  section.querySelector('.empty').hidden=count>0;
  root.querySelector('.jump a[href="#'+section.id+'"] span').textContent=count;
  total+=count;
 }
 const status=root.querySelector('.status');
 if(status)status.hidden=total>0;
 const kick=root.querySelector('.kick');
 if(kick)root.querySelector('.past').hidden=Date.parse(kick.dataset.event)>Date.now();
}
refresh();setInterval(refresh,30000);window.addEventListener('pageshow',refresh);
})();
