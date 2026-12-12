"""Prueba de extremo a extremo de cuentas y sincronización contra el proyecto real de Supabase.
Necesita un usuario de prueba con contraseña (solo para la prueba; la app usa enlace por correo):
  LUMB_TEST_EMAIL=... LUMB_TEST_PASSWORD=... python3 tests/account.py [--keep]
Simula la vuelta desde el enlace del correo (#access_token=…) en dos «dispositivos» distintos y comprueba:
inicio de sesión, subida y unión del progreso, borrado de guardados entre dispositivos, curso y eliminación de cuenta.
Sin --keep, al final elimina la cuenta de prueba desde la propia app."""
import os, sys, json, time, subprocess, urllib.request
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
URL = "https://uawvsledxqzbpimcycks.supabase.co"; KEY = "sb_publishable_ZX5Aj1G9VjX9HKkqq2z8sQ_M1cfdkPb"
EMAIL, PW = os.environ["LUMB_TEST_EMAIL"], os.environ["LUMB_TEST_PASSWORD"]
def tok():
  r = urllib.request.Request(URL + "/auth/v1/token?grant_type=password", data=json.dumps({"email": EMAIL, "password": PW}).encode(), headers={"apikey": KEY, "Content-Type": "application/json"})
  return json.load(urllib.request.urlopen(r))
def rest(path, t):
  r = urllib.request.Request(URL + path, headers={"apikey": KEY, "Authorization": "Bearer " + t})
  return json.load(urllib.request.urlopen(r))
srv = subprocess.Popen(["python3", os.path.join(REPO, "tests", "serve.py"), "8774", REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
ok = 0; fails = []; errs = []
def check(n, c, extra=""):
  global ok
  if c: ok += 1; print("PASS |", n)
  else: fails.append(n); print("FAIL |", n, extra)
B = "http://127.0.0.1:8774/index.html"
try:
  with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    def device():
      c = br.new_context(); pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
      pg.on("dialog", lambda d: d.accept())
      t = tok()
      pg.goto(f"{B}#access_token={t['access_token']}&refresh_token={t['refresh_token']}&expires_in=3600&token_type=bearer&type=magiclink")
      pg.wait_for_selector(".acct", timeout=15000); time.sleep(2.5)
      return c, pg
    A, pa = device()
    check("vuelta del enlace → perfil con sesión", "#/perfil" in pa.url and "Tu cuenta" in pa.inner_text(".acct"))
    check("muestra el correo", EMAIL in pa.inner_text(".acct"))
    # Dispositivo A: guarda, lee y aprueba un test
    pa.evaluate("SQ.UserRepo.toggleFav('c-numero-pi'); SQ.UserRepo.markSeen('c-taino'); SQ.UserRepo.courseQuiz('rd-america','m1',80)")
    time.sleep(4.5)
    t = tok()["access_token"]
    st = rest("/rest/v1/user_state?select=data", t)
    check("estado subido a la nube", st and "c-numero-pi" in st[0]["data"].get("favs", []) and "c-taino" in st[0]["data"].get("seen", {}))
    cp = rest("/rest/v1/course_progress?select=course_id,done_items,quiz", t)
    check("progreso del curso en la nube", any(r["course_id"] == "rd-america" and r["quiz"].get("m1") == 80 for r in cp), str(cp))
    check("bag y recientes no viajan", "bag" not in st[0]["data"] and "recent" not in st[0]["data"])
    # Dispositivo B con progreso propio: al entrar se une con el de A
    Bc, pb = device()
    pb.evaluate("SQ.UserRepo.markRead('a-pompeya')"); time.sleep(4.5)
    u = pb.evaluate("SQ.UserRepo.get()")
    check("B recibe los guardados de A", "c-numero-pi" in u["favs"])
    check("B recibe el test aprobado de A", u["courses"].get("rd-america", {}).get("quiz", {}).get("m1") == 80)
    pb.evaluate("location.hash='#/academia/rd-america'"); time.sleep(.8)
    check("curso muestra el test superado", "Test superado (80" in pb.inner_text("#view"))
    # B quita el guardado; A lo pierde al sincronizar (no reaparece por la unión)
    pb.evaluate("SQ.UserRepo.toggleFav('c-numero-pi')"); time.sleep(4.5)
    pa.evaluate("location.hash='#/perfil'"); time.sleep(.5); pa.click("[data-act=acct-sync]"); time.sleep(3)
    ua = pa.evaluate("SQ.UserRepo.get()")
    check("quitar un guardado se propaga", "c-numero-pi" not in ua["favs"])
    check("A recibe la lectura de B", "a-pompeya" in ua["read"])
    # Cerrar sesión en A
    pa.click("[data-act=acct-out]"); time.sleep(1.5)
    check("cerrar sesión", pa.evaluate("!SQ_SYNC.session()") and "Guarda tu progreso" in pa.inner_text(".acct"))
    check("el progreso sigue en el dispositivo tras cerrar sesión", "a-pompeya" in pa.evaluate("SQ.UserRepo.get()")["read"])
    if "--keep" not in sys.argv:
      pb.evaluate("location.hash='#/perfil'"); time.sleep(.5); pb.click("[data-act=acct-del]"); time.sleep(3)
      try: tok(); gone = False
      except Exception: gone = True
      check("eliminar cuenta borra el acceso", gone)
    br.close()
finally:
  srv.terminate()
print("errores:", errs)
print(f"{ok}/{ok + len(fails)} PASS", ("FALLAN: " + ", ".join(fails)) if fails else "")
