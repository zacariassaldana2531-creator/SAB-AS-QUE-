"""Auditoría de accesibilidad automática (axe-core, reglas WCAG 2.0/2.1/2.2 A y AA) en las rutas principales.
Uso: python3 tests/a11y.py [ruta/a/axe.min.js]   (por defecto /tmp/axe/node_modules/axe-core/axe.min.js)
Requiere axe-core: npm i axe-core@4 en /tmp/axe. Solo detecta lo automatizable; no sustituye una revisión manual."""
import os, sys, subprocess, time, json
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
AXE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/axe/node_modules/axe-core/axe.min.js"
ROUTES = ["#/", "#/academia", "#/academia/rd-america", "#/explorar", "#/categoria/matematicas", "#/articulo/a-rayo-sol", "#/dato/c-pez-leon-caribe", "#/quiz", "#/buscar", "#/guardados", "#/paises", "#/metodologia", "#/anatomia", "#/quimica", "#/gobernantes", "#/coleccion/sociedad"]
AXE_SRC = open(AXE).read()
srv = subprocess.Popen(["python3", os.path.join(REPO, "tests", "serve.py"), "8771", REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
total = {}
try:
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for theme in ["dark", "light"]:
      pg = b.new_page(viewport={"width": 390, "height": 844}, color_scheme=theme)
      pg.goto("http://127.0.0.1:8771/index.html"); pg.wait_for_selector(".daily")
      for r in ROUTES:
        pg.evaluate(f"location.hash='{r}'"); time.sleep(.6)
        pg.evaluate(AXE_SRC + ";0")
        res = pg.evaluate("""async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});return r.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length,ex:v.nodes.slice(0,2).map(x=>x.target.join(' ')+' :: '+(x.failureSummary||'').split('\\n').slice(1,2).join(''))}))}""")
        for v in res:
          k = v["id"]; total.setdefault(k, []).append(f"[{theme}] {r} x{v['n']} {v['impact']} :: {v['ex'][0] if v['ex'] else ''}")
      pg.close()
    b.close()
finally:
  srv.terminate()
for k, v in total.items():
  print(k, len(v)); [print("   ", x[:260]) for x in v[:4]]
print("REGLAS CON INCUMPLIMIENTOS:", len(total))
