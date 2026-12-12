"""Prueba de lectura sin conexión (sw.js): instala el service worker, corta la red y comprueba
que la app, un artículo, la búsqueda y una página estática siguen funcionando."""
import os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
srv = subprocess.Popen(["python3", os.path.join(REPO, "tests", "serve.py"), "8772", REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
ok = 0; fails = []; errs = []
def check(name, cond):
  global ok
  if cond: ok += 1
  else: fails.append(name)
try:
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    B = "http://127.0.0.1:8772"
    pg.goto(B + "/"); pg.wait_for_selector(".daily")
    pg.evaluate("navigator.serviceWorker.ready"); time.sleep(1.5)
    pg.reload(); pg.wait_for_selector(".daily"); time.sleep(1)
    check("sw controla la página", pg.evaluate("!!navigator.serviceWorker.controller"))
    pg.goto(B + "/articulo/a-rayo-sol/"); time.sleep(1)  # visita online de una página estática
    pg.goto(B + "/"); pg.wait_for_selector(".daily")
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_selector(".daily", timeout=10000)
    check("inicio sin conexión", pg.locator(".daily").count() == 1)
    pg.evaluate("location.hash='#/articulo/a-rayo-sol'"); time.sleep(.5)
    check("artículo sin conexión", pg.locator(".art h1").count() == 1)
    pg.evaluate("location.hash='#/buscar?q=pez%20le%C3%B3n'"); time.sleep(.6)
    check("búsqueda sin conexión", pg.locator(".rowc").count() >= 1)
    pg.evaluate("location.hash='#/buscar?q=lindemann'"); time.sleep(1.2)
    check("búsqueda de texto completo sin conexión", pg.locator('a[href$="#/dato/c-numero-pi"]').count() >= 1)
    pg.evaluate("location.hash='#/dato/c-manglares'"); time.sleep(1.2)
    check("texto completo de una categoría no visitada", pg.locator(".art h1").count() == 1 and pg.locator(".deep").count() == 1)
    pg.goto(B + "/articulo/a-rayo-sol/"); time.sleep(.5)
    check("página estática visitada", pg.locator("h1").count() >= 1)
    pg.goto(B + "/dato/c-pez-leon-caribe/"); time.sleep(1.2)
    check("página estática no visitada → app", "#/dato/c-pez-leon-caribe" in pg.url and pg.locator(".art h1").count() == 1)
    ctx.set_offline(False)
    b.close()
finally:
  srv.terminate()
print("errores:", errs)
print(f"{ok}/{ok + len(fails)} PASS", ("FALLAN: " + ", ".join(fails)) if fails else "")
