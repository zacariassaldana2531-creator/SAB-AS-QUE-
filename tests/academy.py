"""Academia: lista de cursos, página de curso, test de módulo y curso completado (sin cuenta)."""
import os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
srv = subprocess.Popen(["python3", os.path.join(REPO, "tests", "serve.py"), "8775", REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
ok = 0; fails = []; errs = []
def check(n, c, extra=""):
  global ok
  if c: ok += 1; print("PASS |", n)
  else: fails.append(n); print("FAIL |", n, extra)
try:
  with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8775/index.html"); pg.wait_for_selector(".daily")
    check("banner de Academia en inicio", pg.locator('a.acad-banner').count() == 1)
    pg.evaluate("location.hash='#/academia'"); time.sleep(.5)
    check("8 cursos", pg.locator(".ccard").count() == 8, str(pg.locator(".ccard").count()))
    pg.click('a[href="#/academia/universo"]'); time.sleep(.6)
    check("curso: 4 módulos y 20 lecturas", pg.locator(".cmod").count() == 4 and pg.locator(".crow").count() == 20)
    check("aviso de revisión editorial", "En revisión editorial" in pg.inner_text("#view"))
    # Test del módulo 1 acertando todo
    pg.click('[data-act=course-quiz][data-m=m1]'); time.sleep(.5)
    check("abre el test del módulo", "test del módulo" in pg.inner_text("#view").lower())
    def answer_all(correct=True):
      for _ in range(15):
        if pg.locator('[data-act=q-ans]').count() == 0: break
        qt = pg.inner_text(".qcard h2")
        good = pg.evaluate("t => { const q = SQ_CONTENT.questions.find(x => x.q === t); return q ? q.o[q.a] : null }", qt)
        btns = pg.locator('[data-act=q-ans]')
        texts = [btns.nth(k).inner_text().split("\n")[-1].strip() for k in range(btns.count())]
        k = texts.index(good) if correct else next(x for x in range(len(texts)) if texts[x] != good)
        btns.nth(k).click(); time.sleep(.15)
        pg.click('[data-act=q-next]'); time.sleep(.2)
    answer_all(True)
    check("resultado del test 100 %", "Volver al curso" in pg.inner_text("#view"))
    check("se guarda el test del curso", pg.evaluate("SQ.UserRepo.course('universo').quiz.m1") == 100)
    pg.click('[data-act=q-course-back]'); time.sleep(.5)
    check("vuelve al curso con test superado", "#/academia/universo" in pg.url and "Test superado (100" in pg.inner_text("#view"))
    # Test suspendido no aprueba
    pg.click('[data-act=course-quiz][data-m=m2]'); time.sleep(.4); answer_all(False)
    check("test suspendido no cuenta como superado", pg.evaluate("SQ.UserRepo.course('universo').quiz.m2") == 0 and "Repasar las lecturas" in pg.inner_text("#view"))
    pg.click('[data-act=q-quit]') if pg.locator('[data-act=q-quit]').count() else pg.click('[data-act=q-course-back]'); time.sleep(.4)
    # Completar: leer todo y aprobar todos los módulos
    pg.evaluate("""() => { const c = SQ.ContentRepo.courses().find(x => x.id === 'universo'); c.modules.forEach(m => { m.items.forEach(i => SQ.UserRepo.markSeen(i.id)); SQ.UserRepo.courseQuiz('universo', m.id, 90); }); }""")
    xp0 = pg.evaluate("SQ.UserRepo.get().xp")
    pg.evaluate("location.hash='#/academia'"); time.sleep(.3); pg.evaluate("location.hash='#/academia/universo'"); time.sleep(.6)
    check("curso completado", "Curso completado" in pg.inner_text("#view") and pg.evaluate("!!SQ.UserRepo.course('universo').done"))
    check("+100 XP al completar (una sola vez)", pg.evaluate("SQ.UserRepo.get().xp") == xp0 + 100)
    pg.reload(); pg.wait_for_selector(".art", timeout=8000); time.sleep(.4)
    check("el progreso persiste al recargar", "Curso completado" in pg.inner_text("#view") and pg.evaluate("SQ.UserRepo.get().xp") == xp0 + 100)
    pg.evaluate("location.hash='#/quiz'"); time.sleep(.4)
    check("el quiz normal sigue funcionando", pg.locator('[data-act=q-start]').count() >= 1)
    pg.evaluate("location.hash='#/perfil'"); time.sleep(.4)
    check("tarjeta de cuenta sin sesión", "Guarda tu progreso en la nube" in pg.inner_text(".acct"))
    b.close()
finally:
  srv.terminate()
print("errores:", errs)
print(f"{ok}/{ok + len(fails)} PASS", ("FALLAN: " + ", ".join(fails)) if fails else "")
