(() => {
  'use strict';
  const c=window.DPRO_SHUTTLE_CONFIG||{}, q=new URLSearchParams(location.search);
  if(c.environment!=='demo'||c.facilityCode!=='dpro_clinic_shuttle_demo'||q.get('demo')!=='1'||q.get('mock')==='1'||q.get('preview')==='1'||q.get('embed_demo')==='1')return;
  function start(){
    if(document.getElementById('clinic-demo-nav-r1'))return;
    const nav=document.createElement('nav');nav.id='clinic-demo-nav-r1';nav.setAttribute('aria-label','公開DEMOの役割切り替え');
    const label=document.createElement('strong');label.textContent='公開DEMO｜架空データ専用';nav.append(label);
    for(const [p,n] of [['index.html','役割一覧'],['member.html','患者・ご家族'],['owner.html','管理・配車PC'],['owner-ipad.html','受付iPad'],['staff.html','運転員・添乗員']]){const a=document.createElement('a');a.href=p+'?demo=1';a.textContent=n;if(location.pathname.endsWith('/'+p))a.setAttribute('aria-current','page');nav.append(a)}
    const note=document.createElement('span');note.textContent='実在する患者情報は入力しないでください。';nav.append(note);
    document.body.prepend(nav);
    const css=document.createElement('style');css.textContent='#clinic-demo-nav-r1{position:relative;z-index:4;display:flex;align-items:center;flex-wrap:wrap;gap:6px;padding:10px 12px;background:#eaf7f2;color:#163d32;border-bottom:1px solid #b8dacc;font:600 13px/1.4 system-ui,sans-serif}#clinic-demo-nav-r1 strong,#clinic-demo-nav-r1 span{display:block}#clinic-demo-nav-r1 a{padding:9px 10px;min-height:38px;background:white;border:1px solid #b8dacc;border-radius:8px;color:#135b48;text-decoration:none}#clinic-demo-nav-r1 a[aria-current=page]{background:#0f766e;color:white}#clinic-demo-nav-r1 span{font-size:12px;width:100%}';document.head.append(css);
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();