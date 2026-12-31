(() => {
  const id = 'G-LX345FK865';
  const key = 'w4u-analytics-v1';
  const banner = document.getElementById('analytics-choice');
  const settings = document.getElementById('analytics-settings');
  function read() {
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      if (saved && saved.until > Date.now()) return saved.choice;
    } catch {}
  }
  let active = false;
  function start() {
    if (active || !['www.winning4upicks.com','winning4upicks.com'].includes(location.hostname)) return;
    active = true;
    window.dataLayer = window.dataLayer || [];
    function gtag(){window.dataLayer.push(arguments)}
    window.gtag = gtag;
    gtag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    gtag('js', new Date());
    gtag('config', id, {allow_google_signals:false,allow_ad_personalization_signals:false,
      page_location:location.origin+location.pathname,page_referrer:document.referrer.split(/[?#]/)[0]});
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id='+id;
    document.head.appendChild(script);
    function event(name,params) {
      if (active) gtag('event',name,{send_to:id,...params});
    }
    document.addEventListener('click',e=>{
      const link=e.target.closest('a');
      if(link && link.hostname==='www.cappertek.com') event('cappertek_click',{source_page:location.pathname});
    },true);
    document.getElementById('range')?.addEventListener('change',()=>event('calculator_use',{tool_name:'price_slider'}));
    document.getElementById('calc')?.addEventListener('submit',()=>{
      const n=document.getElementById('number').valueAsNumber;
      if (document.getElementById('type').value==='decimal'?n>1:Math.abs(n)>=100)
        event('calculator_use',{tool_name:'odds_converter'});
    });
  }
  function stop(){
    window['ga-disable-'+id]=true;
    active=false;
    for(const cookie of document.cookie.split(';')){
      const name=cookie.trim().split('=')[0];
      if(name==='_ga'||name.startsWith('_ga_')){
        for(const d of ['', '; Domain=winning4upicks.com','; Domain=www.winning4upicks.com'])
          document.cookie=name+'=; Max-Age=0; Path=/'+d;
      }
    }
  }
  function choose(choice){
    try{localStorage.setItem(key,JSON.stringify({choice,until:Date.now()+180*86400000}))}catch{}
    banner.hidden=true;
    if(choice==='yes') start();
    else if(active){stop();location.reload()}
  }
  settings.onclick=()=>{banner.hidden=false;banner.querySelector('button').focus()};
  banner.querySelector('[data-allow]').onclick=()=>choose('yes');
  banner.querySelector('[data-decline]').onclick=()=>choose('no');
  const saved=read();
  if(saved==='yes')start();
  else if(saved!=='no')banner.hidden=false;
  window.addEventListener('storage',e=>{if(e.key===key && active && read()!=='yes'){stop();location.reload()}});
  window.addEventListener('pageshow',e=>{if(e.persisted && active && read()!=='yes'){stop();location.reload()}});
})();
