import os as _os
REPO = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
import subprocess,time,json
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8768", REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
errs=[];bad=[]
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]);pg=b.new_page(viewport={"width":390,"height":844})
    pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto("http://127.0.0.1:8768/index.html");pg.wait_for_selector(".daily")
    ids=pg.evaluate("SQ.ContentRepo.all().map(i=>[i.id,i.type])")
    for i,t in ids:
      pg.evaluate(f"location.hash='#/{'articulo' if t=='articulo' else 'dato'}/{i}'");time.sleep(.04)
      ok=pg.locator(".art h1").count()==1 and pg.locator(".sources li").count()>=1 and pg.locator(".empty").count()==0
      if not ok: bad.append(i)
    cats=pg.evaluate("SQ.ContentRepo.categories().map(c=>c.id)")
    for c in cats:
      pg.evaluate(f"location.hash='#/categoria/{c}'");time.sleep(.05)
      n=pg.evaluate(f"SQ.ContentRepo.all().filter(i=>i.cat==='{c}').length")
      if n==0 or pg.locator(".rowc").count()<min(10,n): bad.append('cat:'+c)
    print("páginas",len(ids),"categorías",len(cats),"con problema:",bad,"errores:",errs)
    b.close()
finally: srv.terminate()
