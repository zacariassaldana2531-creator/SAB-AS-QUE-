import os as _os
REPO = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
import subprocess, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8769", REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
B = "http://127.0.0.1:8769/index.html"; res=[]; errs=[]
def ck(n,c,i=""): res.append(("PASS" if c else "FAIL",n,i))
try:
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
    pg.goto(B); pg.wait_for_selector(".daily")
    ck("banner países en inicio", pg.locator(".ctry-banner").count()==1)
    pg.locator(".ctry-banner").click(); pg.wait_for_selector("#cgrid .ctry")
    ck("lista con 195 países", pg.locator("#cgrid .ctry").count()==195, str(pg.locator("#cgrid .ctry").count()))
    time.sleep(.6); pg.screenshot(path="tests/shots/c-list.png")
    pg.fill("#cq","santo domingo"); time.sleep(.3)
    vis = pg.locator("#cgrid .ctry:not([hidden])").count()
    ck("filtro por capital", vis==1 and "República Dominicana" in pg.locator("#cgrid .ctry:not([hidden])").first.inner_text(), str(vis))
    pg.fill("#cq",""); pg.locator('.seg button:has-text("Oceanía")').click(); time.sleep(.3)
    ck("filtro Oceanía = 14", pg.locator("#cgrid .ctry").count()==14, str(pg.locator("#cgrid .ctry").count()))
    pg.goto(B+"#/pais/do"); pg.wait_for_selector(".flag-hero img"); time.sleep(.8)
    txt = pg.locator(".kvs").inner_text()
    ck("ficha RD: capital, moneda, idioma", all(x in txt for x in ["Santo Domingo","peso dominicano","español"]))
    ck("ficha RD: origen del nombre e historia", "Origen del nombre" in pg.content() and "Un poco de historia" in pg.content())
    pg.screenshot(path="tests/shots/c-do.png"); pg.screenshot(path="tests/shots/c-do-full.png", full_page=True)
    pg.locator('.art-actions [data-act="fav"]').click(); time.sleep(.2)
    pg.goto(B+"#/guardados"); pg.wait_for_selector(".view .rowc, .view .empty"); time.sleep(.5)
    ck("país guardado aparece en Guardados", "República Dominicana" in pg.locator(".view").inner_text())
    pg.goto(B+"#/buscar?q=japon"); time.sleep(1.2)
    ck("búsqueda encuentra país", "Japón" in pg.locator("#results").inner_text())
    # Quiz de banderas
    pg.goto(B+"#/quiz"); pg.wait_for_selector('[data-act="q-start"]')
    pg.locator('[data-act="q-cat"][data-v="paises"]').click(); pg.locator('[data-act="q-start"]').click()
    qs=[]; flags=0
    for k in range(10):
      pg.wait_for_selector(".qcard h2"); qs.append(pg.locator(".qcard h2").inner_text())
      if pg.locator(".qflag").count(): flags+=1
      opts = pg.locator(".ans").all_inner_texts()
      if len(set(opts))!=4: ck(f"opciones únicas q{k}", False, str(opts))
      pg.locator(".ans").first.click(); pg.locator('[data-act="q-next"]').click()
    pg.wait_for_selector(".score-ring")
    ck("quiz de países completo", True, f"{flags} con bandera; ej: {qs[:3]}")
    # Todas las fichas y banderas
    bad=[]
    isos = pg.evaluate("SQ_COUNTRIES.map(c=>c.iso.toLowerCase())")
    for i in isos:
      pg.evaluate(f"location.hash='#/pais/{i}'")
      pg.wait_for_function("() => !!(document.querySelector('.flag-hero img') && document.querySelector('.flag-hero img').complete)", timeout=5000)
      ok = pg.evaluate("(()=>{const im=document.querySelector('.flag-hero img');return im.naturalWidth>0 && document.querySelectorAll('.kv').length>=4 && !!document.querySelector('.prose p')})()")
      if not ok: bad.append(i)
    ck("195 fichas con bandera, datos y texto", not bad, str(bad))
    ow = pg.evaluate("document.documentElement.scrollWidth-innerWidth"); ck("sin scroll horizontal", ow<=0, str(ow))
    pg.goto(B+"#/pais/il"); time.sleep(.8); pg.screenshot(path="tests/shots/c-il.png", full_page=True)
    d = b.new_page(viewport={"width":1366,"height":900}); d.goto(B+"#/paises"); d.wait_for_selector("#cgrid .ctry"); time.sleep(.8); d.screenshot(path="tests/shots/c-desk.png")
    b.close()
finally: srv.terminate()
for r in res: print(*r, sep=" | ")
print("ERRORS:", errs[:10]); print(f"{sum(r[0]=='PASS' for r in res)}/{len(res)} PASS")
