import os as _os
REPO = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
import subprocess, time, sys, os
from playwright.sync_api import sync_playwright
ROOT = sys.argv[1] if len(sys.argv) > 1 else REPO
srv = subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8775", ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
B = "http://127.0.0.1:8775/"
OUT = "/home/claude/tests/shots/chem"; os.makedirs(OUT, exist_ok=True)
R, E = [], []
def ck(n, c, i=""): R.append(("PASS" if c else "FAIL", n, i))
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for label, vp, mob in [("mobile", {"width": 390, "height": 844}, True), ("desktop", {"width": 1366, "height": 900}, False)]:
            ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, device_scale_factor=2 if mob else 1)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, l=label: E.append(f"[{l}] {e}"))
            pg.on("console", lambda m, l=label: E.append(f"[{l}] {m.text}") if m.type == "error" and "429" not in m.text and "Failed to load resource" not in m.text else None)
            pg.goto(B + "index.html"); pg.wait_for_selector(".daily")
            ck(f"{label}: banner de química en inicio", pg.locator(".banners .chem-banner").count() == 1)
            pg.click(".banners .chem-banner"); pg.wait_for_selector("#ptable .pt-c")
            ck(f"{label}: 118 casillas", pg.locator("#ptable .pt-c").count() == 118, str(pg.locator("#ptable .pt-c").count()))
            ck(f"{label}: 13 temas de fundamentos", pg.locator(".lesson-row").count() == 13)
            ck(f"{label}: 10 familias", pg.locator(".fam-box").count() == 10)
            sw = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            ck(f"{label}: sin scroll horizontal de página", sw <= 1, str(sw))
            # posiciones
            pos = pg.evaluate("""() => { const r = s => document.querySelector(`#ptable a[href$="/${s}"]`).getBoundingClientRect(); const h=r('hidrogeno'), he=r('helio'), fe=r('hierro'), la=r('lantano'), og=r('oganeson'); return {heRight: he.left > fe.left, sameRow: Math.abs(h.top-he.top)<2, laBelow: la.top > og.top}; }""")
            ck(f"{label}: posiciones de la tabla", all(pos.values()), str(pos))
            pg.screenshot(path=f"{OUT}/{label}-tabla.png", full_page=False)
            # filtro por familia
            pg.click('.pt-legend [data-v="gasnoble"]'); time.sleep(.2)
            ck(f"{label}: filtro gases nobles", pg.locator("#ptable .pt-c.hit").count() == 7, str(pg.locator("#ptable .pt-c.hit").count()))
            ck(f"{label}: descripción de familia", "Gases nobles" in pg.inner_text("#pt-fam-desc"))
            pg.click('.pt-legend [data-v=""]'); time.sleep(.2)
            pg.fill("#eq", "oro"); time.sleep(.2)
            ck(f"{label}: búsqueda en la tabla", "Oro" in pg.inner_text("#elist"), pg.inner_text("#elist")[:80])
            pg.fill("#eq", "Fe"); time.sleep(.2)
            ck(f"{label}: búsqueda por símbolo", "Hierro" in pg.inner_text("#elist"))
            pg.fill("#eq", "")
            # ficha
            pg.goto(B + "index.html#/quimica/elemento/hierro"); pg.wait_for_selector(".el-hero h1")
            t = pg.inner_text(".art.elem")
            ck(f"{label}: ficha del hierro", all(s.lower() in t.lower() for s in ["Hierro", "Para qué sirve y en qué se usa", "En datos", "Descubrimiento", "Origen del nombre", "Fuentes y referencias", "hemoglobina"]))
            ck(f"{label}: ficha con fuentes PubChem", pg.locator('.sources a[href*="pubchem.ncbi.nlm.nih.gov/element/26"]').count() == 1)
            ck(f"{label}: título de página", "Hierro" in pg.title(), pg.title())
            ck(f"{label}: vecinos", "Manganeso" in t and "Cobalto" in t)
            sw = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            ck(f"{label}: ficha sin scroll horizontal", sw <= 1, str(sw))
            pg.screenshot(path=f"{OUT}/{label}-hierro.png", full_page=True)
            pg.click('.art-top [data-act="fav"]'); time.sleep(.2)
            pg.goto(B + "index.html#/quimica/elemento/oganeson"); pg.wait_for_selector(".el-hero h1")
            ck(f"{label}: aviso de propiedades previstas", "predicciones teóricas" in pg.inner_text(".art.elem"))
            # tema
            pg.goto(B + "index.html#/quimica/tema/acidos-bases"); pg.wait_for_selector(".art-head h1")
            t = pg.inner_text(".art")
            ck(f"{label}: tema ácidos y bases", "pH" in t and "OpenStax" in t and "Siguiente tema" in t)
            pg.screenshot(path=f"{OUT}/{label}-tema.png", full_page=True)
            # guardados y búsqueda
            pg.goto(B + "index.html#/guardados?tab=quimica"); pg.wait_for_selector(".view .h1")
            time.sleep(.8)
            ck(f"{label}: favorito de química en Guardados", "Hierro" in pg.inner_text(".view"))
            pg.goto(B + "index.html#/buscar?q=neon"); time.sleep(1)
            ck(f"{label}: búsqueda global muestra química", "Química" in pg.inner_text("#results") and "Neón" in pg.inner_text("#results"))
            pg.goto(B + "index.html#/perfil"); pg.wait_for_selector(".stats")
            ck(f"{label}: estadística de elementos", "Elementos químicos" in pg.inner_text(".stats"))
            # quiz
            pg.goto(B + "index.html#/quimica"); pg.wait_for_selector('[data-act="q-chem"]')
            pg.click('[data-act="q-chem"]'); pg.wait_for_selector(".qcard")
            ck(f"{label}: quiz de química arranca", "química" in pg.inner_text(".qcard").lower())
            good = 0
            for k in range(10):
                opts = pg.locator("#answers .ans").count()
                if opts == 4 or opts == 3: good += 1
                pg.click("#answers .ans >> nth=0"); pg.wait_for_selector(".feedback")
                fb = pg.inner_text(".feedback")
                if k == 0: ck(f"{label}: feedback con fuente", "Fuente" in fb and "Ver el elemento" in fb, fb[:120])
                pg.click('[data-act="q-next"]')
            ck(f"{label}: 10 preguntas con 3-4 opciones", good == 10, str(good))
            pg.wait_for_selector(".score-ring")
            # páginas estáticas
            pg.goto(B + "quimica/hierro/"); 
            ck(f"{label}: página estática de elemento", "Hierro" in pg.inner_text("h1") and pg.locator(".sources li").count() >= 3)
            pg.goto(B + "quimica/"); ck(f"{label}: índice estático", pg.locator('a[href^="/quimica/"]').count() >= 130)
            ctx.close()
        b.close()
finally:
    srv.terminate()
for r in R: print(*r, sep=" | ")
print("ERRORS:", E)
print(f"{sum(1 for r in R if r[0]=='PASS')}/{len(R)} PASS")
