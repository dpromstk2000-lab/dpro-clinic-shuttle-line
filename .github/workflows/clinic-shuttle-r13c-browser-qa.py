import os,json,mimetypes,re,sys,traceback,unicodedata
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
ROOT=Path.cwd();OUT=Path(os.environ.get('QA_OUT','/tmp/clinic-support-r13c'));OUT.mkdir(parents=True,exist_ok=True)
BASE='https://dpromstk2000-lab.github.io/dpro-clinic-shuttle-line/';ORIGIN='https://dpromstk2000-lab.github.io';API='dpro-clinic-shuttle-line-api.dpromstk2000.workers.dev';DATE=datetime.now(ZoneInfo('Asia/Tokyo')).date().isoformat()
FAC={'id':'qa-facility','facilityCode':'dpro_clinic_shuttle_demo','facilityName':'QA 架空診療所','environment':'demo','timezone':'Asia/Tokyo'}
RIDER={'id':'qa-rider','riderCode':'QA-R01','fullName':'QA 架空患者','canViewSchedule':True,'canRequestChange':True,'transportSupportLevel':'supervision','requiresHandover':True,'isActive':True}
STOP={'id':'qa-stop','version':1,'stopOrder':1,'stopStatus':'planned','plannedPickupAt':DATE+'T08:00:00+09:00','plannedDropoffAt':DATE+'T09:00:00+09:00','rider':RIDER,'pickupLocation':{'locationName':'QA 自宅'},'dropoffLocation':{'locationName':'QA 診療所'}}
RUN={'id':'qa-run','runCode':'QA 送迎便','serviceType':'pickup','runStatus':'planned','scheduledStartAt':DATE+'T08:00:00+09:00','routeGroupCode':'QA','vehicle':{'vehicleName':'QA 車両'},'stops':[STOP],'assignments':[]}
results=[];writes=[];errors=[];blocked=[];pdfs=[]
def route(r):
 u=urlparse(r.request.url);method=r.request.method
 if method not in ('GET','HEAD','OPTIONS'):writes.append(method+' '+u.path);r.abort();return
 if u.hostname==API:
  headers={'Access-Control-Allow-Origin':ORIGIN,'Access-Control-Allow-Headers':'authorization,content-type,accept','Access-Control-Allow-Methods':'GET, OPTIONS'}
  if method=='OPTIONS':r.fulfill(status=204,headers=headers);return
  d=parse_qs(u.query).get('serviceDate',[DATE])[0]
  mapping={'/v1/dashboard/today':{'dashboard':{'runCount':1,'riderStopCount':1,'pendingChangeRequestCount':0,'openIncidentCount':0,'emergencyIncidentCount':0,'runs':[]}},'/v1/runs':{'runs':[RUN]},'/v1/riders':{'riders':[RIDER]},'/v1/guardians':{'guardians':[]},'/v1/guardian-rider-links':{'links':[]},'/v1/regular-schedules':{'regularSchedules':[]},'/v1/locations':{'locations':[]},'/v1/staff':{'staff':[]},'/v1/vehicles':{'vehicles':[]},'/v1/change-requests':{'changeRequests':[]},'/v1/reservations':{'reservations':[]},'/v1/contact-hub':{'contacts':[]},'/v1/settings':{'settings':{}},'/v1/member/home':{'serviceDate':d,'member':{'fullName':'QA 家族'},'riders':[RIDER],'stops':[],'schedules':[],'reservations':[],'reservationLocations':[],'changeRequests':[]}}
  if u.path not in mapping:blocked.append('unmapped '+u.path);r.fulfill(status=404,json={'ok':False},headers=headers);return
  r.fulfill(status=200,json={'ok':True,**mapping[u.path]},headers=headers);return
 if r.request.url.startswith(BASE):
  p=(ROOT/(u.path.split('/dpro-clinic-shuttle-line/',1)[1] or 'index.html')).resolve()
  if p.is_file() and ROOT.resolve() in p.parents:r.fulfill(status=200,body=p.read_bytes(),content_type=(mimetypes.guess_type(str(p))[0] or 'application/octet-stream')+('; charset=utf-8' if p.suffix in ('.js','.html','.css','.json') else ''));return
  if u.path.endswith('favicon.ico'):r.fulfill(status=204);return
  blocked.append('missing '+u.path);r.fulfill(status=404);return
 if u.hostname=='static.line-scdn.net':r.fulfill(status=200,content_type='application/javascript',body='/* blocked external SDK */');return
 blocked.append('external '+str(u.hostname)+u.path);r.abort()
def ctx(b,screen,role,w,h,env='demo'):
 c=b.new_context(viewport={'width':w,'height':h},has_touch=w<=390,service_workers='block',timezone_id='Asia/Tokyo');c.route('**/*',route);c.set_default_timeout(4000);c.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
 f={**FAC,'environment':env,'facilityCode':FAC['facilityCode'] if env=='demo' else 'qa-production'};s={'token':'qa-fixture-token','role':role,'facility':f,'loginMode':'admin' if role=='admin' else 'staff','member':{'fullName':'QA 家族'},'staff':{'fullName':'QA スタッフ'},'demo':env=='demo'}
 key='dpro_clinic_shuttle_member_session_v1' if screen=='member.html' else 'dpro_clinic_shuttle_session_v1_staff' if screen=='staff.html' else 'dpro_clinic_shuttle_session_v1'
 c.add_init_script(f"if(location.origin==={json.dumps(ORIGIN)}&&location.pathname.endsWith({json.dumps('/'+screen)}))sessionStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(s,ensure_ascii=False))});")
 return c
def rect(p,s):
 x=p.locator(s).bounding_box();v=p.viewport_size;assert x and x['x']>=-1 and x['y']>=-1 and x['x']+x['width']<=v['width']+1 and x['y']+x['height']<=v['height']+1,(s,x,v);return x
def open_popup(p,s,w):
 if s.startswith('owner') and w<=900 and not p.locator('body').evaluate("e=>e.classList.contains('sidebar-open')"):p.locator('.menu-toggle').click()
 e=p.locator('[data-cs-support]');e.scroll_into_view_if_needed();e.click();p.locator('.cs-dialog[open]').wait_for();return e
def test_screen(b,s,r,w,h):
 c=ctx(b,s,r,w,h);p=c.new_page()
 try:
  p.goto(BASE+s+'?demo=1',wait_until='domcontentloaded');p.locator('[data-cs-support][data-cs-verified="1"]').wait_for();p.wait_for_timeout(150);assert p.locator('[data-cs-support]').count()==1 and p.locator('#dpro-tutorial-launcher').count()==0
  e=open_popup(p,s,w);rect(p,'.cs-dialog');cards=p.locator('.cs-grid .cs-card');assert cards.count()==3;assert [cards.nth(i).locator('strong').inner_text() for i in range(3)]==['役割別操作ガイド','体験型チュートリアル','印刷用操作マニュアル'];boxes=[a.bounding_box() for a in cards.all()];assert (boxes[0]['y']<boxes[1]['y']<boxes[2]['y']) if w<=650 else (boxes[0]['x']<boxes[1]['x']<boxes[2]['x']);p.screenshot(path=str(OUT/f'popup-{s}-{r}-{w}.png'));p.keyboard.press('Escape');assert p.locator('.cs-dialog').is_hidden()
  open_popup(p,s,w)
  with p.expect_popup() as pi:p.locator('.cs-blue').click()
  g=pi.value;g.locator(f'#roles [data-role="{r}"][aria-pressed="true"]').wait_for();assert g.evaluate('window.opener===null');g.close()
  open_popup(p,s,w)
  with p.expect_popup() as pi:p.locator('.cs-yellow').click()
  g=pi.value;g.locator(f'#roles [data-role="{r}"][aria-pressed="true"]').wait_for();assert g.evaluate('window.opener===null');g.close()
  open_popup(p,s,w);assert p.locator('.cs-green[data-cs-start]').count()==1;p.locator('.cs-green').click();p.locator('.cs-tour:not([hidden])').wait_for();n=10 if s.startswith('owner') else 4
  for i in range(n):
   p.wait_for_timeout(50);assert p.locator('.cs-count').inner_text()==f'{i+1} / {n}';assert p.locator('.cs-tour-status').inner_text()=='',('missing target',i,p.locator('.cs-tour-status').inner_text());a=rect(p,'.cs-tour');z=rect(p,'.cs-highlight');ix=max(0,min(a['x']+a['width'],z['x']+z['width'])-max(a['x'],z['x']));iy=max(0,min(a['y']+a['height'],z['y']+z['height'])-max(a['y'],z['y']));assert ix*iy<=1,('overlap',i,a,z);p.locator('[data-next]').click()
  assert p.locator('.cs-tour').is_hidden()
 finally:c.close()
def test_docs(b,r):
 c=ctx(b,'none.html',r,1440,900);p=c.new_page();stage='guide initial'
 try:
  p.goto(BASE+'guide-center.html?role='+r);p.locator(f'#roles [data-role="{r}"][aria-pressed=true]').wait_for()
  norm=lambda s:re.sub(r'\s+','',unicodedata.normalize('NFKC',s or '').replace('‧','・').replace('·','・'))
  stage='desktop guide topics'
  topics=p.locator('#toc button').evaluate_all("els=>els.map(e=>({id:e.dataset.item,text:e.textContent}))")
  assert topics,(r,stage,'no topics')
  for t in topics:
   a=p.locator(f'#toc button[data-item="{t["id"]}"]');a.click();assert p.locator(f'#toc button[data-item="{t["id"]}"][aria-current=true]').count()==1,(r,stage,t,'active')
   actual=p.locator('#content h2').first.text_content();assert norm(actual)==norm(t['text']),(r,stage,t,actual)
  stage='mobile guide'
  p.set_viewport_size({'width':320,'height':640});p.locator('#mobile-topic').wait_for(state='visible');p.wait_for_timeout(100)
  sizes=p.evaluate('({width:document.documentElement.scrollWidth,viewport:innerWidth})');assert sizes['width']<=sizes['viewport']+1,(r,stage,'overflow',sizes)
  options=p.locator('#mobile-topic option').evaluate_all('els=>els.map(e=>({id:e.value,text:e.textContent}))');assert options==topics,(r,stage,'topic mismatch',options,topics)
  for o in options:
   p.locator('#mobile-topic').select_option(value=o['id']);actual=p.locator('#content h2').first.text_content();assert norm(actual)==norm(o['text']),(r,stage,o,actual)
   assert p.locator('#mobile-topic').input_value()==o['id'],(r,stage,o,'selection mismatch')
   sizes=p.evaluate('({width:document.documentElement.scrollWidth,viewport:innerWidth})');assert sizes['width']<=sizes['viewport']+1,(r,stage,o,'overflow',sizes)
  stage='print initial'
  p.set_viewport_size({'width':1440,'height':900});p.goto(BASE+'clinic-support-print.html?role='+r);p.locator('#manual h1').wait_for();p.evaluate('()=>{window.__print=0;window.print=()=>{window.__print++;};}');assert p.evaluate('window.__print')==0,(r,stage,'print counter initialization')
  for i,t in enumerate(['quick','detail'],1):
   stage='print click '+t
   p.locator('#'+t).click();assert p.evaluate('window.__print')==i,(r,stage,'print count',p.evaluate('window.__print'))
   heads=p.locator('#manual section h3').all_text_contents();assert len(heads)==len(topics)+1,(r,stage,'section count',len(heads),len(topics))
   stage='PDF output '+t
   f=OUT/f'manual-{r}-{t}.pdf';p.pdf(path=str(f),prefer_css_page_size=True,print_background=True);reader=PdfReader(f);n=len(reader.pages);assert n==1 if t=='quick' else n>=1,(r,t,n)
   for k,pp in enumerate(reader.pages):assert abs(float(pp.mediabox.width)-595.28)<3 and abs(float(pp.mediabox.height)-841.89)<3 and len((pp.extract_text() or '').strip())>30,(r,t,k,'page size or text',str(pp.mediabox),len(pp.extract_text() or ''))
   text=norm(''.join(pp.extract_text() or '' for pp in reader.pages));missing=[x for x in heads if norm(x) not in text];assert not missing,(r,t,'missing heading',missing);pdfs.append({'role':r,'type':t,'pages':n,'headings':len(heads)})
 except Exception:
  print('DOCS STAGE',r,stage,flush=True)
  try:p.screenshot(path=str(OUT/f'docs-fail-{r}.png'),full_page=True)
  except Exception:pass
  raise
 finally:c.close()
def check(label,fn):
 try:fn();results.append({'test':label,'result':'PASS'});print('PASS',label,flush=True)
 except Exception as e:results.append({'test':label,'result':'FAIL','reason':repr(e),'traceback':traceback.format_exc()});print('FAIL',label,repr(e),flush=True);traceback.print_exc()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox'])
 mode=sys.argv[1] if len(sys.argv)>1 else 'all'
 if mode in ('all','docs'):
  for role in ['admin','dispatcher','reception','driver','attendant','guardian']:check('docs/'+role,lambda r=role:test_docs(b,r))
 if mode!='docs':
  for s,r in [('owner.html','admin'),('owner.html','dispatcher'),('owner.html','reception'),('owner-ipad.html','admin'),('owner-ipad.html','dispatcher'),('owner-ipad.html','reception'),('staff.html','driver'),('staff.html','attendant'),('member.html','guardian')]:
   for w,h in [(1440,900),(768,900),(390,844),(320,640)]:
    if mode not in ('all',str(w)):continue
    check(f'{s}/{r}/{w}',lambda s=s,r=r,w=w,h=h:test_screen(b,s,r,w,h))
 b.close()
report={'checks':results,'pass':sum(x['result']=='PASS' for x in results),'fail':sum(x['result']=='FAIL' for x in results),'attempted_non_read_requests':writes,'page_errors':errors,'blocked_requests':blocked,'pdfs':pdfs,'scope':'isolated route-fulfilled Chromium, existing session fixture; no real auth/API/public network'}
(OUT/f'RESULT-{mode}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False),flush=True)
sys.exit(1 if report['fail'] or writes or errors or blocked else 0)
