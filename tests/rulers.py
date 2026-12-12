import os as _os
REPO = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
import subprocess, time, sys, os, json
from playwright.sync_api import sync_playwright
ROOT = sys.argv[1] if len(sys.argv) > 1 else REPO
srv = subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8776", ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
B = "http://127.0.0.1:8776/"
OUT = "/home/claude/tests/shots/rulers"; os.makedirs(OUT, exist_ok=True)
R, E = [], []
def ck(n, c, i=""): R.append(("PASS" if c else "FAIL", n, i))
REQ = ["sargon-de-acad","narmer","ramses-ii","hatshepsut","ciro-el-grande","dario-i","jerjes-i","alejandro-magno","filipo-ii","julio-cesar","augusto","cleopatra","anibal","trajano","constantino","qin-shi-huang","wu-de-han","ashoka","chandragupta","gengis-kan","kublai-kan","tamerlan","saladino","harun-al-rashid","mansa-musa","shaka-zulu","ezana","sundiata-keita","carlomagno","guillermo-el-conquistador","ricardo-corazon-de-leon","soliman-el-magnifico","mehmed-ii","isabel-la-catolica","carlos-v","moctezuma-ii","pachacutec","atahualpa","akbar","napoleon"]
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for label, vp, mob in [("mobile", {"width": 390, "height": 844}, True), ("desktop", {"width": 1366, "height": 900}, False)]:
            ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, device_scale_factor=2 if mob else 1)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, l=label: E.append(f"[{l}] {e}"))
            pg.on("console", lambda m, l=label: E.append(f"[{l}] {m.text}") if m.type == "error" and "429" not in m.text and "Failed to load resource" not in m.text else None)
            pg.goto(B + "index.html"); pg.wait_for_selector(".daily")
            ck(f"{label}: banner en inicio", pg.locator(".banners .gov-banner").count() == 1)
            ck(f"{label}: banner de química intacto", pg.locator(".banners .chem-banner").count() == 1)
            pg.click(".banners .gov-banner"); pg.wait_for_selector("#ggrid .gov-card")
            n = pg.locator("#ggrid .gov-card").count(); ck(f"{label}: 41 tarjetas", n == 41, str(n))
            if label == "mobile":
                data = pg.evaluate("SQ_RULERS.rulers.map(r => r.slug)")
                miss = [s for s in REQ if s not in data]; ck("los 40 de la lista están", not miss, str(miss))
                bad = pg.evaluate("(() => { const S = new Set(SQ_RULERS.rulers.map(r => r.slug)); return SQ_RULERS.rulers.filter(r => !r.sources.length || r.words < 450 || !r.rel.every(x => S.has(x.s))).map(r => r.slug); })()")
                ck("todas con fuentes, extensión y relaciones válidas", not bad, str(bad))
                ck("sin imágenes", pg.evaluate("SQ_RULERS.rulers.filter(r => r.img).length") == 0)
            sw = pg.evaluate("document.documentElement.scrollWidth - innerWidth"); ck(f"{label}: sin scroll horizontal", sw <= 1, str(sw))
            pg.screenshot(path=f"{OUT}/{label}-hub.png", full_page=False)
            # filtros
            pg.click('.gov-filters [data-to*="epoca=media"]'); pg.wait_for_function("location.hash.includes('epoca=media')"); time.sleep(.3)
            nm = pg.locator("#ggrid .gov-card").count(); ck(f"{label}: filtro Edad Media", 0 < nm < 41 and "Carlomagno" in pg.inner_text("#ggrid") and "Napoleón" not in pg.inner_text("#ggrid"), str(nm))
            pg.click('.gov-filters [data-to*="region=africa"]'); time.sleep(.3)
            t = pg.inner_text("#ggrid"); ck(f"{label}: filtro combinado África medieval", "Mansa Musa" in t and "Sundiata" in t and "Carlomagno" not in t, t[:100])
            pg.goto(B + "index.html#/gobernantes?tipo=sultan"); pg.wait_for_selector("#ggrid .gov-card")
            t = pg.inner_text("#ggrid"); ck(f"{label}: filtro sultanes", "Solimán" in t and "Saladino" in t and "Harún" in t and "Napoleón" not in t)
            pg.goto(B + "index.html#/gobernantes"); pg.wait_for_selector("#ggrid .gov-card")
            pg.select_option('select[data-act="gov-civ"]', "Incas"); pg.wait_for_function("location.hash.includes('civ=')"); time.sleep(.3)
            ck(f"{label}: filtro civilización", pg.locator("#ggrid .gov-card").count() == 2, str(pg.locator("#ggrid .gov-card").count()))
            pg.goto(B + "index.html#/gobernantes"); pg.wait_for_selector("#ggrid .gov-card")
            pg.fill("#gq", "hastings"); time.sleep(.2)
            vis = pg.locator("#ggrid .gov-card:not([hidden])").count(); ck(f"{label}: búsqueda en la galería", vis >= 1 and "Guillermo" in pg.inner_text("#ggrid .gov-card:not([hidden]) >> nth=0"), str(vis))
            pg.fill("#gq", "")
            # cronología
            ck(f"{label}: barras de cronología", pg.locator(".gch-row").count() >= 10)
            pg.click(".gev-b >> nth=0"); time.sleep(.2)
            x = pg.inner_text(".gev-x:not([hidden])"); ck(f"{label}: evento abre explicación", "Leer la biografía" in x and len(x) > 80, x[:80])
            pg.click('[data-to*="crono=moderna"]'); time.sleep(.3)
            ck(f"{label}: cronología moderna", "Napoleón" in pg.inner_text(".gov-chrono"))
            pg.screenshot(path=f"{OUT}/{label}-crono.png", full_page=False)
            # ficha
            pg.goto(B + "index.html#/gobernantes/alejandro-magno"); pg.wait_for_selector(".gov-art h1")
            t = pg.inner_text(".gov-art")
            ck(f"{label}: ficha completa", all(s.lower() in t.lower() for s in ["Alejandro Magno", "Nacimiento", "Reinado", "Curiosidades verificadas", "Su vida y su época", "Figuras relacionadas", "Fuentes y referencias", "Filipo II"]))
            ck(f"{label}: fuentes enlazadas", pg.locator('.sources a[href*="wikipedia.org"]').count() >= 1)
            ck(f"{label}: título", "Alejandro" in pg.title(), pg.title())
            ck(f"{label}: contemporáneos o relacionados", pg.locator(".gov-relc").count() >= 2)
            sw = pg.evaluate("document.documentElement.scrollWidth - innerWidth"); ck(f"{label}: ficha sin scroll horizontal", sw <= 1, str(sw))
            pg.screenshot(path=f"{OUT}/{label}-alejandro.png", full_page=True)
            pg.click('.art-top [data-act="fav"]'); time.sleep(.2)
            pg.goto(B + "index.html#/gobernantes/pachacutec"); pg.wait_for_selector(".gov-art h1")
            ck(f"{label}: leyenda señalada en Pachacútec", "mitológica" in pg.inner_text(".gov-art"))
            # recorrer todas las fichas
            if label == "mobile":
                bad = []
                for s in REQ + ["atila"]:
                    pg.goto(B + f"index.html#/gobernantes/{s}"); pg.wait_for_selector(".gov-art h1")
                    if pg.locator(".sources li").count() < 1 or pg.locator(".gov-tl li").count() < 3: bad.append(s)
                ck("las 41 fichas se abren con fuentes y cronología", not bad, str(bad))
            pg.goto(B + "index.html#/guardados?tab=gobernantes"); pg.wait_for_selector(".view .h1"); time.sleep(.8)
            ck(f"{label}: favorito en Guardados", "Alejandro Magno" in pg.inner_text(".view"))
            pg.goto(B + "index.html#/buscar?q=hastings"); time.sleep(1.2)
            ck(f"{label}: búsqueda global", "Reyes, emperadores" in pg.inner_text("#results") and "Guillermo" in pg.inner_text("#results"))
            pg.goto(B + "index.html#/categoria/historia"); time.sleep(.8)
            ck(f"{label}: banner en Historia", pg.locator(".gov-banner").count() == 1)
            pg.goto(B + "index.html#/perfil"); pg.wait_for_selector(".stats")
            ck(f"{label}: estadística", "Biografías de gobernantes" in pg.inner_text(".stats"))
            # quiz
            pg.goto(B + "index.html#/gobernantes"); pg.wait_for_selector('[data-act="q-gov"]')
            pg.click('[data-act="q-gov"]'); pg.wait_for_selector(".qcard")
            ck(f"{label}: quiz arranca", "reyes y emperadores" in pg.inner_text(".qcard").lower())
            good = 0
            for k in range(10):
                opts = pg.locator("#answers .ans").count()
                if opts == 4: good += 1
                pg.click("#answers .ans >> nth=0"); pg.wait_for_selector(".feedback")
                if k == 0: fb = pg.inner_text(".feedback"); ck(f"{label}: feedback con fuente", "Fuente" in fb and "Leer la biografía" in fb, fb[:120])
                pg.click('[data-act="q-next"]')
            ck(f"{label}: 10 preguntas con 4 opciones", good == 10, str(good))
            # estáticas
            pg.goto(B + "gobernantes/napoleon/"); ck(f"{label}: página estática", "Napoleón" in pg.inner_text("h1") and pg.locator(".sources li").count() >= 1)
            pg.goto(B + "gobernantes/"); ck(f"{label}: índice estático", pg.locator('a[href^="/gobernantes/"]').count() >= 41)
            ctx.close()
        b.close()
finally:
    srv.terminate()
for r in R: print(*r, sep=" | ")
print("ERRORS:", E)
print(f"{sum(1 for r in R if r[0]=='PASS')}/{len(R)} PASS")
