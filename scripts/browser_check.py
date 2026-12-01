"""Run genuine compiled UI and API, using loopback when available or an explicit ASGI bridge."""
from pathlib import Path
import sys,json,subprocess,time,os,urllib.request, csv, io
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from app.main import app
ROOT=Path(__file__).resolve().parents[1]; ASSETS=ROOT/'assets'; ASSETS.mkdir(exist_ok=True)
origin='http://127.0.0.1:8767'; checks=[]; calls=[]; mode='loopback HTTP'; server=None
try:
 server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8767','--no-access-log'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 for _ in range(20):
  try: urllib.request.urlopen(origin+'/api/baseline',timeout=.3);break
  except Exception: time.sleep(.15)
 else: mode='in-process ASGI bridge'
 if os.environ.get("ASGI_BRIDGE"): mode="in-process ASGI bridge"; origin="http://appstudio.test"
 with sync_playwright() as p:
  executable=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
  browser=p.chromium.launch(executable_path=executable,args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':1440,'height':1100},device_scale_factor=1,accept_downloads=True)
  client=TestClient(app); errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('request',lambda r:calls.append(r.url))
  if mode!='loopback HTTP':
   def local_api(_,url,method,body,ctype):
    assert url.startswith('/api/'); calls.append(origin+url)
    response=client.request(method,url,content=body,headers={'Content-Type':ctype})
    return {'status':response.status_code,'body':response.text,'headers':dict(response.headers)}
   page.expose_binding('localApi',local_api)
   static=ROOT/'app'/'static'
   html=(static/'index.html').read_text().replace('<link rel="stylesheet" href="theme.css">','<style>'+(static/'theme.css').read_text()+'</style>').replace('<script defer src="app.js"></script>','')
   page.set_content(html)
   page.evaluate('''() => {window.fetch=async (url,o={})=>{const body=o.body instanceof Blob?await o.body.text():o.body||null;const r=await window.localApi(url,o.method||'GET',body,o.headers?.['Content-Type']||'application/json');return new Response(r.body,{status:r.status,headers:r.headers});};window.__downloaded='';const click=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){if(this.download){window.__downloaded=this.download;return;}click.call(this);};}''')
   page.add_script_tag(content=(static/'app.js').read_text())
  else:page.goto(origin)
  def wait():page.get_by_text('Scenario reconciled. Actions do not post actual cash.').wait_for()
  def check(name,cond):
   assert cond,name;checks.append(name)
  wait();check('baseline 330250', '€330,250' in page.locator('#kpis').inner_text());check('baseline overdue', '€800,000' in page.locator('#kpis').inner_text());page.screenshot(path=str(ASSETS/'dashboard.png'),full_page=True);page.locator('#kpis').screenshot(path=str(ASSETS/'media-kpis.png'));page.locator('.topgrid .panel').first.screenshot(path=str(ASSETS/'media-ageing.png'));page.locator('.work .scroll').first.screenshot(path=str(ASSETS/'media-ranking.png'));page.locator('.topgrid .panel').nth(1).screenshot(path=str(ASSETS/'media-scenario.png'))
  page.locator('#worklist button').filter(has_text='Horizon Equipment').click();check('missing history displayed','Insufficient history' in page.locator('#details').inner_text());page.locator('#priority').fill('1');page.locator('#override').fill('30000');page.locator('#owner').fill('Finance team');page.locator('#astatus').select_option('Committed');page.get_by_role('button',name='Apply action').click();wait();check('manual priority', 'Horizon Equipment' in page.locator('#worklist tr').first.inner_text());check('override reflected','€30,000' in page.locator('#worklist tr').first.inner_text());page.screenshot(path=str(ASSETS/'action.png'),full_page=True);page.locator('.detailgrid').screenshot(path=str(ASSETS/'media-action.png'));page.locator('#worklist tr').first.screenshot(path=str(ASSETS/'media-action-row.png'))
  page.locator('#clear').click();wait();check('restore suggested action','€330,250' in page.locator('#kpis').inner_text())
  for i in range(4):page.locator('#rate'+str(i)).evaluate('(e)=>{e.value=100;e.dispatchEvent(new Event("input"))}')
  page.get_by_role('button',name='Apply scenario').click();wait();check('100% capped at 760k','€760,000' in page.locator('#kpis').inner_text() and '€490,000' in page.locator('#kpis').inner_text());page.screenshot(path=str(ASSETS/'recovery.png'),full_page=True)
  page.locator('#sales').fill('0');page.get_by_role('button',name='Apply scenario').click();wait();check('zero sales N/A','N/A' in page.locator('#impact').inner_text());
  page.get_by_role('button',name='Restore synthetic').click();page.get_by_text('€330,250',exact=True).first.wait_for();wait();check('reset','€330,250' in page.locator('#kpis').inner_text())
  raw=(ROOT/'data'/'invoices.csv').read_text(); rows=list(csv.DictReader(io.StringIO(raw))); rows[0]['gross']='105000'; buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
  page.locator('#import').set_input_files({'name':'synthetic_changed.csv','mimeType':'text/csv','buffer':buf.getvalue().encode()});page.get_by_text('IMPORTED DATA · LOCAL ONLY',exact=True).wait_for();check('changed synthetic imported','€1,255,000' in page.locator('#kpis').inner_text());
  page.locator('#import').set_input_files({'name':'invalid.csv','mimeType':'text/csv','buffer':b'bad,headers\n1,2'});page.locator('#error').wait_for();check('invalid import previous valid state','€1,255,000' in page.locator('#kpis').inner_text());
  if mode!='loopback HTTP':
   page.locator('#export').click();page.wait_for_function("window.__downloaded==='collection_worklist.csv'");check('worklist download initiated (bridge)',True)
  else:
   with page.expect_download() as download:page.locator('#export').click()
   check('worklist download',download.value.suggested_filename=='collection_worklist.csv')
  page.locator('#reset').click();page.get_by_text('SYNTHETIC DATA',exact=True).wait_for();page.locator('#theme').click();check('light mode',page.locator('body').evaluate('(e)=>e.classList.contains("light")'));page.screenshot(path=str(ASSETS/'light.png'),full_page=True);page.locator('#theme').click();page.locator('#studio').click();check('studio',page.locator('body').evaluate('(e)=>e.classList.contains("studio")'));page.screenshot(path=str(ASSETS/'studio.png'),full_page=True);page.locator('#studio').click();
  if mode=='loopback HTTP':
   page.locator('#full').click();page.wait_for_timeout(100);check('fullscreen',page.evaluate('!!document.fullscreenElement'));page.locator('#full').click()
  else:check('fullscreen control present (actual fullscreen pending Windows)',page.locator('#full').is_visible())
  page.set_viewport_size({'width':430,'height':932});check('mobile no document overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'));page.screenshot(path=str(ASSETS/'mobile.png'),full_page=True);
  check('no page errors',not errors);check('no external requests',all(x.startswith(origin+'/') or x.startswith('blob:'+origin) for x in calls));browser.close()
finally:
 if server:server.terminate();server.wait(timeout=5)
print(json.dumps({'mode':mode,'checks':checks,'passed':len(checks),'page_errors':errors,'external_requests':[x for x in calls if not x.startswith(origin+'/') and not x.startswith('blob:'+origin)]},indent=2))
