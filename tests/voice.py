import os as _os
REPO = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."))
import subprocess, time, json
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(["python3", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "serve.py"), "8771", REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
B="http://127.0.0.1:8771/index.html"; res=[]; errs=[]
def ck(n,c,i=""): res.append(("PASS" if c else "FAIL",n,i))
MOCK="""
(()=>{const V=[{name:'Mónica',lang:'es-ES',voiceURI:'mon',localService:true},{name:'Paulina',lang:'es-MX',voiceURI:'pau',localService:true},{name:'Eddy (Español (México))',lang:'es-MX',voiceURI:'eddy',localService:true},{name:'Jorge (mejorada)',lang:'es-ES',voiceURI:'jorge',localService:true},{name:'Juan',lang:'es-MX',voiceURI:'juan',localService:true},{name:'Grandpa',lang:'es-ES',voiceURI:'gp',localService:true},{name:'Samantha',lang:'en-US',voiceURI:'sam',localService:true}];
window.__log=[];window.__t0=0;
class U{constructor(t){this.text=t}}
window.SpeechSynthesisUtterance=U;
const ss={getVoices:()=>V,cancel(){this._q=null;window.__log.push({cancel:1,at:performance.now()})},addEventListener(){},
 speak(u){const at=performance.now();window.__log.push({t:u.text,voice:u.voice&&u.voice.name,rate:u.rate,pitch:u.pitch,at});setTimeout(()=>u.onend&&u.onend(),u.text.length*5)}};
Object.defineProperty(window,'speechSynthesis',{value:ss,configurable:true});})();
"""
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    ctx=b.new_context(viewport={"width":390,"height":844}); ctx.add_init_script(MOCK)
    pg=ctx.new_page(); pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto(B+"#/articulo/a-transistor"); pg.wait_for_selector(".art .prose")
    pg.locator('.art-actions [data-act="listen"]').click(); time.sleep(14)
    L=[x for x in pg.evaluate("window.__log") if 't' in x]
    ck("elige voz masculina de calidad", L and L[0]['voice']=='Jorge (mejorada)', L and L[0]['voice'])
    ck("ritmo pausado y tono grave", L and L[0]['rate']==0.9 and L[0]['pitch']==0.92)
    ck("lee frase por frase", len(L)>12, str(len(L)))
    gaps=[(L[k+1]['at']-L[k]['at'])-len(L[k]['t'])*5 for k in range(len(L)-1)]
    ck("pausas entre frases (≥300 ms)", min(gaps)>=280, str([round(g) for g in gaps[:8]]))
    ck("pausa larga tras el título (~1 s)", max(gaps[:3])>=1000, str([round(g) for g in gaps[:3]]))
    ck("sin comillas ni %", not any(('«' in x['t'] or '%' in x['t']) for x in L))
    ck("selector de voz visible", pg.locator(".voice-bar select").count()==1)
    opts=pg.locator(".voice-bar select option").all_inner_texts()
    ck("solo voces en español, mejor primero", opts and opts[0].startswith('Jorge') and not any('Samantha' in o for o in opts), str(opts))
    pg.select_option(".voice-bar select","juan"); time.sleep(1.5)
    L2=[x for x in pg.evaluate("window.__log") if 't' in x]
    ck("cambiar voz reinicia con la nueva", L2[-1]['voice']=='Juan', L2[-1]['voice'])
    pg.reload(); pg.wait_for_selector(".art .prose"); pg.evaluate("window.__log=[]")
    pg.locator('.art-actions [data-act="listen"]').click(); time.sleep(1)
    L3=[x for x in pg.evaluate("window.__log") if 't' in x]
    ck("recuerda la voz elegida", L3 and L3[0]['voice']=='Juan')
    pg.locator('.art-actions [data-act="listen"]').click(); n=len(pg.evaluate("window.__log")); time.sleep(2)
    ck("detener corta la lectura", len(pg.evaluate("window.__log"))==n and pg.locator(".voice-bar").count()==0)
    pg.screenshot(path="/tmp/voice.png")
    b.close()
finally: srv.terminate()
for r in res: print(*r, sep=" | ")
print("ERRORS:",errs); print(f"{sum(r[0]=='PASS' for r in res)}/{len(res)} PASS")
