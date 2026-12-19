"""Run from project root with AI files and Playwright installed."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from museum360.web.server import ThreadingHTTPServer,make_handler
from museum360.services import MuseumSystem
import threading, tempfile, os
temp=tempfile.TemporaryDirectory()
output=Path(sys.argv[1] if len(sys.argv)>1 else temp.name)
output.mkdir(parents=True,exist_ok=True)
s=ThreadingHTTPServer(('127.0.0.1',0),make_handler(MuseumSystem(str(Path(temp.name)/'demo.json')),threading.Lock()))
threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_EXECUTABLE'))
 page=b.new_page(viewport=dict(width=1440,height=900))
 page.on('pageerror',lambda e:print('ERROR',e))
 page.goto(f'http://127.0.0.1:{s.server_port}/',wait_until="networkidle")
 def click(name):page.get_by_role('button',name=name,exact=True).click()
 page.locator('.reading-guide summary').click()
 assert page.locator('.reading-guide dd').first.is_visible()
 page.locator('.reading-guide summary').click()
 click('Image library')
 page.wait_for_function("Array.from(document.querySelectorAll('.plate img')).filter(x=>x.naturalWidth).length===15")
 for w in (390,1440):
  page.set_viewport_size(dict(width=w,height=900))
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  page.screenshot(path=output/f'Library-{w}.png',full_page=True)
 for i in range(15):
  page.locator('.plate').nth(i).click()
  page.wait_for_selector('.reference .arabic')
  print('REFERENCE',i,page.locator('.reference').inner_text()[:180])
  assert 'النقل الصوتي' in page.locator('.reference').inner_text()
  if i == 2:
   assert 'May she give all life and power.' in page.locator('.reference').inner_text()
   page.locator('.reference').scroll_into_view_if_needed()
   page.screenshot(path=output/'Reading.png')
   page.set_viewport_size(dict(width=390,height=844))
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   page.screenshot(path=output/'Reading-mobile.png',full_page=True)
   page.set_viewport_size(dict(width=1440,height=900))
  with page.expect_response(lambda res: "/api/hieroglyph/analyze?" in res.url, timeout=60000) as analysis:
   click('Analyze image with YOLO →')
  match = analysis.value.json()["translation"]["status"] == "exact_match"
  page.wait_for_selector('.analysis .sequence',timeout=60000)
  print('YOLO',i,page.locator('.analysis .sequence').inner_text())
  if i in (2,5):
   assert match
  else:
   assert "ترجمة المثال المحفوظ" in page.locator(".hg").inner_text()
  if match:
   page.wait_for_selector(".arabic[dir=rtl]",timeout=5000)
   print("Exact image retrieval:", page.locator(".arabic").inner_text())
   page.screenshot(path=output/f"Prediction-{i}.png",full_page=True)
  click('View reference translation')
  page.wait_for_selector('.reference .arabic')
  click('← All inscriptions')
 b.close()
