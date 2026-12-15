# reuse exact R13C fixture and tests, not its runner
import os,sys
from pathlib import Path
src=Path('.github/workflows/clinic-shuttle-r13c-browser-qa.py').read_text().split('with sync_playwright() as pw:')[0]
exec(src)
# override original route with same existing fixture but deterministic reservation and error conditions
oldroute=route
from datetime import timedelta
api_calls=[]; all_api_calls=[]; fail_dates=set()
def route(r):
 u=urlparse(r.request.url)
 if u.hostname==API:all_api_calls.append((r.request.method,u.path))
 if u.hostname==API and u.path=='/v1/dashboard/today' and r.request.method=='GET':
  r.fulfill(status=200,json={'ok':True,'dashboard':{'runCount':1,'riderStopCount':1,'pendingChangeRequestCount':0,'openIncidentCount':0,'emergencyIncidentCount':0,'runs':[RUN]}},headers={'Access-Control-Allow-Origin':ORIGIN});return
 if u.hostname==API and u.path=='/v1/reservations' and r.request.method=='GET':
  d=parse_qs(u.query).get('serviceDate',[DATE])[0];api_calls.append(d)
  if d in fail_dates:r.fulfill(status=403,json={'ok':False,'error':{'message':'QA fixture access denied'}},headers={'Access-Control-Allow-Origin':ORIGIN});return
  data=[{'id':'qa-res1','riderId':RIDER['id'],'serviceDate':d,'reservationStatus':'return_ready','returnMode':'after_visit_ready','tripType':'return_only','sourceChannel':'web','version':1},{'id':'qa-res2','riderId':RIDER['id'],'serviceDate':d,'reservationStatus':'confirmed','returnMode':'none','tripType':'outbound_to_clinic','sourceChannel':'phone_proxy','version':1,'outboundRequestedTime':'09:00'}]
  r.fulfill(status=200,json={'ok':True,'reservations':data},headers={'Access-Control-Allow-Origin':ORIGIN});return
 return oldroute(r)

def brush(b,s,r,w,h):
 c=ctx(b,s,r,w,h);p=c.new_page()
 try:
  p.goto(BASE+s+'?demo=1',wait_until='domcontentloaded');p.locator('[data-cs-support][data-cs-verified="1"]').wait_for();p.locator('.calendar-grid').wait_for();
  if w<=900:p.locator('.menu-toggle').click();p.wait_for_timeout(250)
  # footer visible without scroll, scrollable navigation at short heights
  e=p.locator('[data-cs-support]');rect(p,'[data-cs-support]'); assert p.locator('#sidebar').bounding_box()['height']>=h-2
  assert p.locator('#sidebar .sidebar-nav').evaluate('e=>e.scrollHeight>=e.clientHeight')
  if w<=900:p.keyboard.press('Escape');p.wait_for_timeout(250)
  p.screenshot(path=str(OUT/f'dashboard-{s}-{r}-{w}.png'),full_page=False)
  if w>900:
   assert p.locator('#clinic-demo-nav-r1').bounding_box()['x']>=p.locator('#sidebar').bounding_box()['width']-1
   assert p.locator('#clinic-demo-safety').bounding_box()['x']>=p.locator('#sidebar').bounding_box()['width']-1
  # Each KPI has its own actual destination, and every destination returns to dashboard.
  selected_date=p.locator('#service-date').input_value()
  for target,title,selector in [('runs','運行予定','#clinic-runs'),('stops','送迎予定（乗降）','#clinic-stops'),('changes','変更依頼','#main-content .content-header'),('attention','注意事項','#clinic-attention')]:
   p.locator(f'.kpi-card[data-section-target="{target}"]').click();p.locator(selector).wait_for();assert p.locator('#page-title').inner_text()==title
   assert p.locator('.kpi-grid').count()==0
   if target in ('runs','stops'):assert p.locator(selector+' tbody tr').count()==1
   back=p.locator('.topbar [data-section-target="today"]');assert back.inner_text().strip()=='← ダッシュボードに戻る';assert back.is_visible()
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.screenshot(path=str(OUT/f'card-{target}-{s}-{w}.png'),full_page=False)
   back.click();p.locator('.kpi-grid').wait_for();p.locator('.calendar-grid').wait_for();assert p.locator('#page-title').inner_text()=='ダッシュボード';assert p.locator('#service-date').input_value()==selected_date
  # monthly previous/next doesn't issue requests; selected date updates actual query
  prev=p.locator('[data-action="calendar-month"][data-delta="-1"]');prev.click();p.locator('[data-action="calendar-month"][data-delta="1"]').click()
  target=(datetime.fromisoformat(DATE).date()+timedelta(days=1)).isoformat();
  if target[:7]!=DATE[:7]:p.locator('[data-action="calendar-month"][data-delta="1"]').click()
  p.locator(f'[data-date="{target}"]').click();p.locator('.calendar-grid').wait_for();assert p.locator('#service-date').input_value()==target;assert p.locator(f'[data-date="{target}"]').inner_text().endswith('2件')
  p.locator('[data-action="calendar-week"]').click();p.locator('#calendar-result').wait_for();p.wait_for_function('document.getElementById("calendar-result")?.textContent.includes("更新しました")');assert p.locator('.cal-day small').all_text_contents().count('2件')>=1
  p.locator('[data-action="return-wait"]').click();p.locator('.panel-title',has_text='帰り便待ち').wait_for();assert p.locator('.data-table tbody tr').count()==1
  p.get_by_role('button',name='全予約を表示').click();p.locator('.panel-title',has_text='予約一覧').wait_for();assert p.locator('.data-table tbody tr').count()==2
  p.locator('.topbar [data-section-target="today"]').click();p.locator('.calendar-grid').wait_for()
  assert p.locator('[data-cs-support]').count()==1
  e=open_popup(p,s,w);assert p.locator('.cs-green[data-cs-start]').count()==1;p.keyboard.press('Escape')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),p.evaluate('[document.documentElement.scrollWidth,innerWidth]')
 finally:c.close()

def sample(b):
 c=ctx(b,'owner.html','admin',1440,900);p=c.new_page();before=len(all_api_calls)
 try:
  p.goto(BASE+'owner.html?demo=1&sample=1',wait_until='domcontentloaded');p.locator('.calendar-grid').wait_for();assert '架空データ' in p.locator('.facility-pill').inner_text();assert len(all_api_calls)==before
  # sample should show weekdays and weekend empty, no network or real auth
  first=datetime.fromisoformat(DATE).date();d=first+timedelta(days=(7-first.weekday())%7)
  if d.isoformat()[:7]!=DATE[:7]:p.locator('[data-action="calendar-month"][data-delta="1"]').click()
  p.locator(f'[data-date="{d.isoformat()}"]').click();p.locator('.data-table tbody tr').first.wait_for();assert p.locator('.data-table tbody tr').count()==3
  p.screenshot(path=str(OUT/'sample-dashboard.png'),full_page=True)
  for target,table_id in [('runs','clinic-runs'),('stops','clinic-stops')]:
   p.locator(f'.kpi-card[data-section-target="{target}"]').click();p.locator(f'#{table_id} tbody tr').first.wait_for();assert p.locator(f'#{table_id} tbody tr').count()==3
   p.locator(f'#{table_id} [data-action="run-detail"]').first.click();p.locator('.modal-dialog').wait_for();assert '患者・乗降状況' in p.locator('.modal-dialog').inner_text();p.locator('[data-modal-close-button]').click()
   p.locator('.topbar [data-section-target="today"]').click();p.locator('.calendar-grid').wait_for()

  p.locator('[data-action="return-wait"]').click();p.locator('.data-table tbody tr').first.wait_for();assert p.locator('.data-table tbody tr').count()==1
  assert p.locator('[data-action="open-reservation-form"]').first.is_disabled();assert p.locator('.modal-dialog').count()==0
  assert len(all_api_calls)==before;assert p.evaluate('sessionStorage.getItem("dpro_clinic_shuttle_session_v1")').find('qa-fixture-token')>=0
 finally:c.close()
def test_read_error(b):
 c=ctx(b,'owner.html','admin',1440,900);p=c.new_page();fail_dates.add(DATE)
 try:
  p.goto(BASE+'owner.html?demo=1',wait_until='domcontentloaded');p.locator('.calendar-grid').wait_for();assert p.locator('.dashboard-reservations [role=alert]').count()==1
  assert p.locator(f'[data-date="{DATE}"] small').inner_text()=='—';assert p.locator('#clinic-runs').count()==1
  fail_dates.remove(DATE);p.locator('.topbar [data-action="refresh"]').click();p.locator('.dash-counts').wait_for();assert p.locator(f'[data-date="{DATE}"] small').inner_text()=='2件'
 finally:fail_dates.discard(DATE);c.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox']);
 for s,r in [('owner.html','admin'),('owner-ipad.html','reception')]:
  for w,h in [(1440,900),(768,900),(390,844),(320,640)]:check('brush/'+s+'/'+r+'/'+str(w),lambda s=s,r=r,w=w,h=h:brush(b,s,r,w,h))
 check('sample',lambda:sample(b));check('read-error',lambda:test_read_error(b));b.close()
report={'checks':results,'pass':sum(x['result']=='PASS' for x in results),'fail':sum(x['result']=='FAIL' for x in results),'writes':writes,'errors':errors,'blocked':blocked,'scope':'isolated Chromium; synthetic existing session; no real auth/API/public network'};(OUT/'BRUSH.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False));sys.exit(1 if report['fail'] or writes or errors or blocked else 0)
