import sys, json, subprocess, time
from playwright.sync_api import sync_playwright

ROOT = sys.argv[1]
OUT = sys.argv[2]
srv = subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8765", ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
BASE = "http://127.0.0.1:8765/index.html"
results, errors = [], []

def check(name, cond, info=""):
    results.append(("PASS" if cond else "FAIL", name, info))

try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for label, vp, mobile in [("mobile", {"width": 390, "height": 844}, True), ("desktop", {"width": 1366, "height": 900}, False)]:
            ctx = b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, l=label: errors.append(f"[{l}] pageerror: {e}"))
            pg.on("console", lambda m, l=label: errors.append(f"[{l}] console.{m.type}: {m.text}") if m.type == "error" else None)
            pg.goto(BASE); pg.wait_for_selector(".daily")
            pg.screenshot(path=f"{OUT}/{label}-home.png", full_page=False)
            pg.screenshot(path=f"{OUT}/{label}-home-full.png", full_page=True)
            check(f"{label}: inicio con dato del día", pg.locator(".daily h3").count() == 1)
            check(f"{label}: todas las categorías", pg.locator(".cats .cat").count() == pg.evaluate("SQ_CONTENT.categories.length"), str(pg.locator(".cats .cat").count()))
            check(f"{label}: descubrimientos rápidos", pg.locator(".rail .quick").count() >= 8)
            check(f"{label}: artículos destacados", pg.locator(".editorial .feat").count() == 1 and pg.locator(".editorial .rowc").count() >= 3)

            # Tarjeta rápida abre explicación
            pg.locator(".rail .quick").first.click(); pg.wait_for_selector("#sheet.open")
            check(f"{label}: tarjeta rápida abre explicación", pg.locator("#sheet .full").count() == 1 and pg.locator("#sheet .sources li").count() >= 1)
            if label == "mobile": pg.screenshot(path=f"{OUT}/{label}-sheet.png")
            pg.keyboard.press("Escape"); time.sleep(.2)
            check(f"{label}: cierre de hoja", not pg.locator("#sheet.open").count())

            # Sorpréndeme: 20 pulsaciones sin repetición
            seen = []
            pg.locator("button.surprise").first.click(); pg.wait_for_selector("#sheet.open")
            seen.append(pg.locator("#sheet-title").inner_text())
            for _ in range(19):
                pg.locator('#sheet [data-act="surprise"]').click(); time.sleep(.05)
                seen.append(pg.locator("#sheet-title").inner_text())
            check(f"{label}: Sorpréndeme 20 veces sin repetir", len(set(seen)) == 20, f"{len(set(seen))} únicos")
            pg.locator('#sheet .x').click(); time.sleep(.2)

            # Búsqueda
            pg.goto(BASE + "#/buscar?q=pulpo"); pg.wait_for_selector("#results")
            n = pg.locator("#results .rowc").count()
            check(f"{label}: búsqueda 'pulpo'", n >= 1, f"{n} resultados")
            pg.fill("#q", "republica dominicana"); time.sleep(.4)
            n2 = pg.locator("#results .rowc").count()
            check(f"{label}: búsqueda sin tildes 'republica dominicana'", n2 >= 3, f"{n2}")
            pg.fill("#q", "xyzzyqq"); time.sleep(.4)
            check(f"{label}: estado vacío de búsqueda", pg.locator("#results .empty").count() == 1)

            # Categoría y filtro
            pg.goto(BASE + "#/categoria/animales"); pg.wait_for_selector(".cat-hero")
            all_n = pg.locator(".rowc").count()
            pg.locator('.seg button:has-text("Mitos")').click(); time.sleep(.3)
            myth_n = pg.locator(".rowc").count()
            check(f"{label}: categoría filtra por tipo", all_n > myth_n > 0, f"todo={all_n} mitos={myth_n}")

            # Artículo: lectura y marcado como leído
            pg.goto(BASE + "#/articulo/a-pulpo"); pg.wait_for_selector(".art .prose")
            check(f"{label}: artículo con apartados, datos, conclusión, fuentes",
                  pg.locator(".prose h2").count() >= 3 and pg.locator(".box li").count() >= 1 and pg.locator(".conclusion").count() == 1 and pg.locator(".sources li").count() >= 1)
            if label == "mobile": pg.screenshot(path=f"{OUT}/{label}-article.png")
            pg.locator("#endread").scroll_into_view_if_needed(); time.sleep(.6)
            check(f"{label}: artículo marcado como leído", "leído" in pg.locator("#endread").inner_text())

            # Favoritos persisten tras recargar
            pg.locator('.art-actions [data-act="fav"]').click(); time.sleep(.1)
            pg.reload(); pg.wait_for_selector(".art")
            check(f"{label}: favorito persiste", pg.locator('.art-actions [data-act="fav"]').get_attribute("aria-pressed") == "true")
            pg.goto(BASE + "#/guardados"); pg.wait_for_selector(".view")
            check(f"{label}: aparece en Guardados", pg.locator(".rowc").count() == 1)

            # Quiz completo
            pg.goto(BASE + "#/quiz"); pg.wait_for_selector('[data-act="q-start"]')
            pg.locator('[data-act="q-level"][data-v="1"]').click()
            pg.locator('[data-act="q-start"]').click()
            qs = []
            for k in range(10):
                pg.wait_for_selector(".qcard h2")
                qs.append(pg.locator(".qcard h2").inner_text())
                pg.locator(".ans").nth(k % 4).click()
                check(f"{label}: explicación tras responder #{k+1}", pg.locator(".feedback p").count() >= 1 and pg.locator(".feedback .fb-src a").count() == 1) if k == 0 else None
                pg.locator('[data-act="q-next"]').click()
            pg.wait_for_selector(".score-ring")
            if label == "mobile": pg.screenshot(path=f"{OUT}/{label}-quiz-result.png", full_page=True)
            check(f"{label}: quiz termina con puntuación, sin repetir preguntas", len(set(qs)) == 10, pg.locator(".score-ring .v").inner_text())
            # Segunda partida prioriza no vistas
            pg.locator('[data-act="q-start"]').click(); pg.wait_for_selector(".qcard h2")
            first2 = pg.locator(".qcard h2").inner_text()
            check(f"{label}: 2.ª partida empieza con pregunta no vista", first2 not in qs)

            # Perfil
            pg.goto(BASE + "#/perfil"); pg.wait_for_selector(".stats")
            pg.fill("#pname", "Zacarías"); pg.keyboard.press("Tab"); time.sleep(.2)
            stats = pg.locator(".stat b").all_inner_texts()
            check(f"{label}: perfil con estadísticas", stats[0].startswith("1") and pg.locator(".js-avatar").first.inner_text() == "Z", " | ".join(stats[:4]))
            if label == "mobile": pg.screenshot(path=f"{OUT}/{label}-profile.png", full_page=True)

            # Navegación: todas las pestañas
            for tab, sel in [("inicio", ".daily"), ("explorar", ".cats"), ("quiz", ".quiz-wrap"), ("guardados", ".view"), ("perfil", ".stats")]:
                nav = ".tabs" if mobile else ".side"
                pg.locator(f'{nav} [data-tab="{tab}"]').click(); pg.wait_for_selector(f'{nav} [data-tab="{tab}"].on', timeout=5000); pg.wait_for_selector(sel)
                check(f"{label}: pestaña {tab}", pg.locator(f'{nav} [data-tab="{tab}"].on').count() == 1)
            pg.goto(BASE + "#/no-existe"); time.sleep(.2)
            check(f"{label}: 404 elegante", pg.locator(".empty").count() == 1)
            # Desbordamiento horizontal
            ow = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            pg.goto(BASE); pg.wait_for_selector(".daily")
            ow2 = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            check(f"{label}: sin scroll horizontal", ow <= 0 and ow2 <= 0, f"{ow},{ow2}")
            if label == "desktop":
                pg.goto(BASE + "#/articulo/a-venus-dia"); pg.wait_for_selector(".art"); pg.screenshot(path=f"{OUT}/desktop-article.png")
            ctx.close()
        b.close()
finally:
    srv.terminate()

for r in results: print(*r, sep=" | ")
print("ERRORS:", json.dumps(errors, ensure_ascii=False, indent=1))
print(f"\n{sum(r[0]=='PASS' for r in results)}/{len(results)} PASS")
