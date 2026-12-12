"""Comprueba que el catálogo dividido (data/) muestra exactamente lo mismo que content.js completo:
mismo texto en artículos y datos, mismos resultados de búsqueda y mismas cifras en «Cómo verificamos»."""
import os, subprocess, time, random, shutil
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
old = os.path.join(REPO, "_parity.html")
shutil.copy(os.path.join(REPO, "index.html"), old)
t = open(old).read().replace('<script src="data/index.js"></script>', '<script src="content.js"></script>'); open(old, "w").write(t)
srv = subprocess.Popen(["python3", os.path.join(REPO, "tests", "serve.py"), "8773", REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
fails = []; n = 0
try:
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    A = b.new_page(); B = b.new_page()
    A.goto("http://127.0.0.1:8773/_parity.html"); A.wait_for_selector(".daily")
    B.goto("http://127.0.0.1:8773/index.html"); B.wait_for_selector(".daily")
    ids = A.evaluate("SQ.ContentRepo.all().map(i=>[i.id,i.type])")
    random.seed(7)
    def txt(pg, h):
      pg.evaluate(f"location.hash='{h}'")
      for _ in range(40):
        time.sleep(.1)
        if pg.locator(".skel").count() == 0: break
      time.sleep(.15)
      return pg.locator("#view, main").first.inner_text()
    for i, ty in random.sample(ids, 60):
      h = f"#/{'articulo' if ty == 'articulo' else 'dato'}/{i}"; n += 1
      if txt(A, h) != txt(B, h): fails.append(h)
    for q in ["lindemann", "pez", "inflación", "taíno", "fotosíntesis", "vikingos casco"]:
      h = "#/buscar?q=" + q; n += 1
      ta, tb = txt(A, h), txt(B, h); time.sleep(.8); tb = txt(B, h)
      if ta != tb: fails.append(h)
    n += 1
    if txt(A, "#/metodologia") != txt(B, "#/metodologia"): fails.append("#/metodologia")
    n += 1
    if A.evaluate("SQ.ContentRepo.all().length") != B.evaluate("SQ.ContentRepo.all().length"): fails.append("número de contenidos")
    b.close()
finally:
  srv.terminate(); os.remove(old)
print(f"{n - len(fails)}/{n} PASS", ("FALLAN: " + ", ".join(fails)) if fails else "")
