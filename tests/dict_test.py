import sys,urllib.parse
from playwright.sync_api import sync_playwright
root=sys.argv[1]; shots=sys.argv[2] if len(sys.argv)>2 else '/home/claude/tests/shots/dict'
import os; os.makedirs(shots,exist_ok=True)
fails=[]
def ok(c,m):
    print(('PASS' if c else 'FAIL'),'|',m); 
    if not c: fails.append(m)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for name,vp in [('mobile',{'width':390,'height':844}),('desktop',{'width':1280,'height':900})]:
        pg=b.new_page(viewport=vp); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        def handle(route):
            w=urllib.parse.unquote(route.request.url.split('/page/html/')[1])
            f=f'/tmp/wk_{w}.html'
            if os.path.exists(f): route.fulfill(status=200,body=open(f).read(),headers={'content-type':'text/html; charset=utf-8','access-control-allow-origin':'*'})
            else: route.fulfill(status=404,body='',headers={'access-control-allow-origin':'*'})
        pg.route('https://es.wiktionary.org/**',handle)
        pg.goto('file://'+root+'/index.html#/dato/c-banco-antiguo'); pg.wait_for_timeout(900)
        # seleccionar «banco» en el texto
        found=pg.evaluate("""()=>{const p=[...document.querySelectorAll('#view .prose p, #view .art-head h1')].find(x=>/banco/i.test(x.textContent));if(!p)return false;
          const w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const i=n.textContent.toLowerCase().indexOf('banco');if(i>=0){const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+5);const s=getSelection();s.removeAllRanges();s.addRange(r);return true}}return false}""")
        ok(found,f'{name}: palabra seleccionada en el texto')
        pg.wait_for_timeout(700)
        ok(pg.locator('.dict-pill').is_visible(),f'{name}: aparece el botón ¿Qué significa?')
        pg.locator('.dict-pill').click(); pg.wait_for_timeout(900)
        card=pg.locator('.dict-card')
        ok(card.is_visible(),f'{name}: se abre la tarjeta')
        ok(card.locator('.dict-ctx mark').count()==1,f'{name}: muestra la frase del texto con la palabra marcada')
        n=card.locator('.dict-defs li').count(); ok(n>=1,f'{name}: muestra acepciones ({n})')
        ok(card.locator('.dict-defs .ex').count()>=1,f'{name}: muestra un ejemplo de uso')
        ok(card.locator('a[href^="https://dle.rae.es/"]').count()==1 and card.locator('a[href*="fundeu.es"]').count()==1,f'{name}: enlaces a RAE y FundéuRAE')
        pg.screenshot(path=f'{shots}/{name}_card.png')
        card.locator('[data-dict-close]').click(); pg.wait_for_timeout(300)
        ok(not card.is_visible(),f'{name}: se cierra')
        # página diccionario: forma flexiva
        pg.goto('file://'+root+'/index.html#/diccionario?q=árboles'); pg.wait_for_timeout(1200)
        t=pg.locator('#dict-result').inner_text()
        ok('forma de' in t and 'árbol' in t,f'{name}: forma flexiva enlaza al lema')
        pg.locator('.dict-search input').fill('fulgurante'); pg.locator('.dict-search button').click(); pg.wait_for_timeout(900)
        ok('fulgura' in pg.locator('#dict-result').inner_text(),f'{name}: búsqueda en la página Diccionario')
        pg.locator('.dict-search input').fill('xqzwv'); pg.locator('.dict-search button').click(); pg.wait_for_timeout(900)
        ok('No encontramos' in pg.locator('#dict-result').inner_text(),f'{name}: palabra inexistente: mensaje honesto')
        pg.screenshot(path=f'{shots}/{name}_page.png')
        # selección larga no activa el botón
        pg.goto('file://'+root+'/index.html#/articulo/a-tectonica-placas'); pg.wait_for_timeout(900)
        pg.evaluate("""()=>{const p=document.querySelector('#view .prose p');const r=document.createRange();r.selectNodeContents(p);const s=getSelection();s.removeAllRanges();s.addRange(r)}"""); pg.wait_for_timeout(700)
        ok(not pg.locator('.dict-pill').is_visible(),f'{name}: un párrafo entero no activa el diccionario')
        ok(not errs,f'{name}: sin errores JS {errs}')
        pg.close()
    b.close()
print(f'{len(fails)} fallos')
