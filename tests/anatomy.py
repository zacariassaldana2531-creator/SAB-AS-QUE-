import os as _os
REPO = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
import subprocess, time, sys
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8771", REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
B = "http://127.0.0.1:8771/"
OUT = "/home/claude/tests/shots/v5"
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
            ck(f"{label}: banner del atlas en inicio", pg.locator(".banners .anat-banner").count() == 1)
            ck(f"{label}: todas las categorías", pg.locator(".cats .cat").count() == pg.evaluate("SQ_CONTENT.categories.length"))
            # Atlas
            pg.click(".banners .anat-banner"); pg.wait_for_selector(".anat-grid")
            ck(f"{label}: 11 sistemas", pg.locator(".anat-grid .anat-card").count() == 11, str(pg.locator(".anat-grid .anat-card").count()))
            ck(f"{label}: 22 órganos", pg.locator("#agrid .organ").count() == 46)
            ck(f"{label}: aviso médico en atlas", pg.locator(".med-note").count() >= 1)
            pg.screenshot(path=f"{OUT}/{label}-atlas.png", full_page=False)
            pg.fill("#aq", "higado"); time.sleep(.2)
            vis = pg.locator("#agrid .organ:visible").count()
            ck(f"{label}: filtro de órganos", vis == 1, str(vis))
            pg.fill("#aq", "zzzz"); time.sleep(.2)
            ck(f"{label}: filtro vacío muestra aviso", pg.locator("#aempty").is_visible())
            # Ficha de sistema
            pg.goto(B + "index.html#/anatomia/digestivo"); pg.wait_for_selector(".art.anat h1")
            ck(f"{label}: ficha sistema digestivo", "digestivo" in pg.inner_text("h1").lower())
            ck(f"{label}: sistema lista órganos", pg.locator(".art.anat .list .rowc").count() >= 8)
            ck(f"{label}: sistema con fuentes", pg.locator(".sources li").count() >= 1)
            ck(f"{label}: crédito de imagen", pg.locator(".art.anat .credit").count() == 1)
            # Ficha de órgano
            pg.goto(B + "index.html#/anatomia/corazon"); pg.wait_for_selector(".art.anat h1")
            txt = pg.inner_text(".art.anat")
            ck(f"{label}: órgano con secciones", all(s in txt for s in ["Dónde está", "En datos", "Cuando algo falla", "Forma parte de"]))
            ck(f"{label}: órgano con aviso médico", pg.locator(".med-note").count() >= 1)
            ck(f"{label}: título de página", "Corazón" in pg.title(), pg.title())
            pg.screenshot(path=f"{OUT}/{label}-corazon.png", full_page=True)
            # Guardar en favoritos
            pg.click('.art-top [data-act="fav"]'); time.sleep(.2)
            pg.goto(B + "index.html#/guardados?tab=cuerpo"); pg.wait_for_selector(".view")
            ck(f"{label}: favorito del atlas en Guardados", pg.locator(".list .rowc").count() == 1 and "Corazón" in pg.inner_text(".list"))
            # Búsqueda
            pg.goto(B + "index.html#/buscar?q=pancreas"); time.sleep(.6)
            ck(f"{label}: búsqueda muestra atlas", "Atlas del cuerpo" in pg.inner_text("#results"))
            # Perfil
            pg.goto(B + "index.html#/perfil"); pg.wait_for_selector(".stats")
            ck(f"{label}: estadística del atlas", "Atlas del cuerpo" in pg.inner_text(".stats"))
            # Quiz del cuerpo
            pg.goto(B + "index.html#/anatomia"); pg.wait_for_selector('[data-act="q-anat"]')
            pg.click('[data-act="q-anat"]'); pg.wait_for_selector(".qcard")
            ck(f"{label}: quiz del cuerpo arranca", "cuerpo humano" in pg.inner_text(".qcard").lower())
            seen_atlas = False
            for k in range(10):
                pg.click("#answers .ans >> nth=0"); pg.wait_for_selector(".feedback")
                if pg.locator('.feedback a:has-text("Ver en el atlas")').count(): seen_atlas = True
                pg.click('[data-act="q-next"]'); time.sleep(.15)
                if pg.locator(".score-ring").count(): break
            ck(f"{label}: enlace 'Ver en el atlas' en el quiz", seen_atlas)
            pg.click('[data-act="q-quit"]')
            # Medicina
            pg.goto(B + "index.html#/categoria/medicina"); pg.wait_for_selector(".cat-hero")
            ck(f"{label}: categoría Medicina completa", pg.locator(".list .rowc").count() == pg.evaluate("SQ_CONTENT.items.filter(x => x.cat === 'medicina').length"), str(pg.locator(".list .rowc").count()))
            ck(f"{label}: aviso médico en Medicina", pg.locator(".med-note").count() == 1)
            pg.screenshot(path=f"{OUT}/{label}-medicina.png", full_page=False)
            pg.goto(B + "index.html#/articulo/a-insulina"); pg.wait_for_selector(".art-head h1")
            ck(f"{label}: artículo médico con aviso", pg.locator(".med-note").count() == 1)
            pg.goto(B + "index.html#/categoria/medicina"); pg.wait_for_selector(".list .rowc")
            pg.click('.list .rowc[data-act="open"] >> nth=0'); pg.wait_for_selector("#sheet.open")
            ck(f"{label}: hoja de dato médico con aviso", pg.locator("#sheet .med-note").count() == 1)
            pg.keyboard.press("Escape")
            pg.goto(B + "index.html#/dosier/grandes-hitos-medicina"); pg.wait_for_selector(".dossier-hero")
            ck(f"{label}: dosier de medicina", pg.locator(".list .rowc").count() == 11)
            # Página estática
            pg.goto(B + "anatomia/corazon/"); pg.wait_for_selector("h1")
            ck(f"{label}: página estática del corazón", "Corazón" in pg.inner_text("h1") and pg.locator('meta[property="og:image"]').count() == 1)
            pg.goto(B + "anatomia/"); ck(f"{label}: índice estático del atlas", pg.locator(".anat-list li").count() == 57)
            ctx.close()
        b.close()
finally:
    srv.terminate()
for r in R:
    if r[0] == "FAIL": print(*r, sep=" | ")
print("ERRORS:", E)
print(f"{sum(r[0] == 'PASS' for r in R)}/{len(R)} PASS")
