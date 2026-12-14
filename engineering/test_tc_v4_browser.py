from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess,time,json,sys
root=Path(__file__).resolve().parent.parent
server=subprocess.Popen([sys.executable,str(root/'START_LOCAL.py'),'--mode','test','--no-browser'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
key='baba_sultan_timeclock_fefo_test_v3'
try:
 print(server.stdout.readline().decode().strip(),flush=True)
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);ctx=b.new_context(accept_downloads=True);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
  page.goto('http://127.0.0.1:8766/TimeClock.html');page.wait_for_selector('#empSelect option',state='attached'); assert not errors,errors
  page.select_option('#lang','en');assert page.locator('#checkin').inner_text()=='Clock in';page.select_option('#lang','so');assert page.locator('#checkin').inner_text()=='Soo gal';page.select_option('#lang','ar');print('PASS language selector and initial render',flush=True)
  page.fill('#managerPin','123456');page.click('#managerUnlock');page.fill('#employeeId','EMP-TEST-001');page.fill('#employeeName','Synthetic Employee');page.fill('#employeePin','4321');page.click('#addEmp');assert page.locator('#alerts').inner_text().find('تم حفظ')>=0
  page.click('#managerLock');assert not page.locator('button[data-tab=control]').is_visible()
  def action(btn):page.fill('#staffPin','4321');page.click('#'+btn)
  action('checkin');assert page.locator('#checkin').is_disabled();page.select_option('#breakReason','REST');action('breakStart');assert page.locator('#checkout').is_disabled();action('breakEnd');action('checkout');assert page.locator('#checkout').is_disabled();raw=page.evaluate(f'JSON.parse(localStorage.getItem({json.dumps(key)}))');assert raw['seq']==4;print('PASS PIN, check-in, break, resume, check-out, duplicate guard',flush=True)
  page.reload();assert page.locator('#checkin').is_enabled();page.fill('#managerPin','123456');page.click('#managerUnlock');page.click('button[data-tab=control]');page.fill('#planEmployee','EMP-TEST-001');page.fill('#planDate','2026-11-28');page.fill('#planStart','09:00');page.fill('#planEnd','17:00');page.click('#savePlan');assert 'EMP-TEST-001' in page.locator('#planList').inner_text();page.click('#savePlan');assert 'سابق' in page.locator('#alerts').inner_text()
  page.fill('#correctEvent',raw['events'][0]['id']);page.fill('#correctReason','Synthetic correction request');page.click('#requestCorrection');page.locator('#correctionList button').first.click();assert 'REVIEWED' in page.locator('#correctionList').inner_text();updated=page.evaluate(f'JSON.parse(localStorage.getItem({json.dumps(key)}))');assert updated['events']==raw['events'];assert len(updated['admin']['audit'])==4;print('PASS persistent events, plan duplicate guard, correction review without original edits, audit',flush=True)
  page.click('button[data-tab=events]');
  with page.expect_download() as d:page.click('#backup')
  backup=d.value.path(); data=json.loads(Path(backup).read_text());assert data['events']==raw['events'];print('PASS private backup export',flush=True)
  page.click('button[data-tab=control]');page.click('#handoff');page.wait_for_url('**/SyncCenter.html?local=1');page.get_by_role('button',name='تحميل لقطة TimeClock المحلية').click();assert page.locator('#events').evaluate('(e)=>e.files.length')==1
  sync=page.locator('#events').evaluate('(e)=>e.files[0].text()');sync=json.loads(sync);assert sync['events']==raw['events'] and not sync.get('manager') and not any('pin' in x for x in sync['employees']);assert page.evaluate("localStorage.getItem('BS_TC_LOCAL_HANDOFF_V4')") is None;print('PASS local handoff, snapshot digest, no PIN, consumed ticket',flush=True)
  page.locator('#v8').set_input_files(str(root/'test/Restaurant_V8.xlsx'));page.locator('#payroll').set_input_files(str(root/'test/Payroll_Master.xlsx'));page.click('#run');page.wait_for_function("!document.querySelector('#run').disabled",timeout=60000);print('SyncCenter:',page.locator('#status').inner_text(),flush=True);assert 'اكتمل الفحص' in page.locator('#status').inner_text();page.click('#run32');page.wait_for_function("!document.querySelector('#run32').disabled",timeout=60000);print('Batch:',page.locator('#batch32status').inner_text(),flush=True);assert not page.locator('#batch32status').inner_text().startswith('BLOCK');print('PASS actual protected workbook read and batch inspection',flush=True)
  assert not errors,errors
  ctx.close();b.close()
finally:
 server.terminate();server.wait(timeout=5)
