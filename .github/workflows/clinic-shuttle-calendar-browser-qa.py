import os,sys,json
from pathlib import Path
exec(Path('.github/workflows/clinic-shuttle-brush-browser-qa.py').read_text().rsplit('with sync_playwright() as pw:',1)[0])
def view(p,v):
 p.locator(f'[data-action="calendar-view"][data-view="{v}"]').click();p.locator(f'[data-action="calendar-view"][data-view="{v}"][aria-pressed="true"]').wait_for()
def week_ready(p):p.wait_for_function('document.querySelector("#calendar-result")?.textContent.includes("更新しました")')
def no_overflow(p):assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
def exercise(b,screen,role,w,h,sample_mode=False):
 c=ctx(b,screen,role,w,h);p=c.new_page();before=len(all_api_calls)
 try:
  p.goto(BASE+screen+'?demo=1'+('&sample=1' if sample_mode else ''),wait_until='domcontentloaded');p.locator('.clinic-calendar').wait_for();
  if sample_mode:
   day=datetime.fromisoformat(DATE).date()+timedelta(days=(7-datetime.fromisoformat(DATE).date().weekday())%7)
   if day.isoformat()[:7]!=DATE[:7]:p.locator('[data-action="calendar-month"][data-delta="1"]').click()
   p.locator(f'[data-date="{day.isoformat()}"]').click();p.locator('.clinic-calendar').wait_for();p.wait_for_function('document.querySelector(".dash-counts")?.textContent.includes("3件")')
  date=p.locator('#service-date').input_value();assert p.locator('[data-view="month"]').get_attribute('aria-pressed')=='true';no_overflow(p)
  view(p,'day');p.locator('.calendar-day-list').wait_for();assert p.locator('.calendar-event').count()==(5 if sample_mode else 2);assert '診療終了後' in p.locator('.calendar-day-list').inner_text();assert '時刻未確定' in p.locator('.calendar-day-list').inner_text();no_overflow(p)
  p.screenshot(path=str(OUT/f'calendar-day-{screen}-{w}-{sample_mode}.png'),full_page=False)
  next_date=(datetime.fromisoformat(date).date()+timedelta(days=1)).isoformat();p.get_by_role('button',name='翌日',exact=True).click();p.locator('.clinic-calendar').wait_for();assert p.locator('#service-date').input_value()==next_date
  p.get_by_role('button',name='前日',exact=True).click();p.locator('.clinic-calendar').wait_for();assert p.locator('#service-date').input_value()==date
  view(p,'week');week_ready(p);assert p.locator('.calendar-week-day').count()==7;assert p.locator('.calendar-week-day .cal-day').count()==7;assert p.locator('.calendar-week-day .calendar-event').count()==(25 if sample_mode else 14);no_overflow(p)
  p.screenshot(path=str(OUT/f'calendar-week-{screen}-{w}-{sample_mode}.png'),full_page=False)
  next_week=(datetime.fromisoformat(date).date()+timedelta(days=7)).isoformat();p.get_by_role('button',name='翌週',exact=True).click();week_ready(p);assert p.locator('#service-date').input_value()==next_week
  p.get_by_role('button',name='前週',exact=True).click();week_ready(p);assert p.locator('#service-date').input_value()==date
  p.locator('.calendar-week-day .cal-day').nth(2).click();week_ready(p);selected=p.locator('#service-date').input_value();assert p.locator(f'.calendar-week-day [data-date="{selected}"]').get_attribute('aria-pressed')=='true';view(p,'month');assert p.locator('.calendar-grid:not(.calendar-week-grid) .cal-day').count()>=28;assert p.locator(f'.cal-day[data-date="{selected}"]').get_attribute('aria-pressed')=='true';no_overflow(p)
  p.locator('.dashboard-reservations [data-section-target="reservations"]').click();p.locator('.clinic-calendar').wait_for();view(p,'day');p.locator('.calendar-day-list').wait_for();assert p.locator('.calendar-person').count()>0;no_overflow(p)
  if sample_mode:assert len(all_api_calls)==before
 finally:c.close()
def week_error(b):
 c=ctx(b,'owner.html','admin',1440,900);p=c.new_page();d=datetime.fromisoformat(DATE).date();bad=(d-timedelta(days=(d.weekday()+1)%7)).isoformat();fail_dates.add(bad)
 try:
  p.goto(BASE+'owner.html?demo=1',wait_until='domcontentloaded');p.locator('.clinic-calendar').wait_for();view(p,'week');p.wait_for_function('document.querySelector("#calendar-result")?.textContent.includes("通信エラー")');assert p.locator(f'[data-date="{bad}"] small').inner_text()=='—';assert p.locator(f'.calendar-week-day:has([data-date="{bad}"]) .calendar-week-events').inner_text()=='未取得';fail_dates.remove(bad);p.locator('[data-action="calendar-week"]').click();week_ready(p);assert p.locator(f'[data-date="{bad}"] small').inner_text()=='2件'
 finally:fail_dates.discard(bad);c.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox'])
 for screen,role in [('owner.html','admin'),('owner-ipad.html','reception')]:
  for w,h in [(1440,900),(768,900),(390,844),(320,640)]:check(f'calendar/{screen}/{role}/{w}',lambda screen=screen,role=role,w=w,h=h:exercise(b,screen,role,w,h))
 check('calendar/sample',lambda:exercise(b,'owner.html','admin',1440,900,True));check('calendar/week-error',lambda:week_error(b));b.close()
report={'checks':results,'pass':sum(x['result']=='PASS' for x in results),'fail':sum(x['result']=='FAIL' for x in results),'writes':writes,'errors':errors,'blocked':blocked,'scope':'isolated Chromium; synthetic existing session; no real auth/API/public network'};(OUT/'CALENDAR.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False));sys.exit(1 if report['fail'] or writes or errors or blocked else 0)
