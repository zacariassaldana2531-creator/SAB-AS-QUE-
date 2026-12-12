import sys,json
from playwright.sync_api import sync_playwright
root=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome');pg=b.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('file://'+root+'/index.html#/');pg.wait_for_timeout(800)
    r=pg.evaluate("""()=>{const out={};const all=SQ.ContentRepo.all();let lt3=0;
      for(const i of all){const r=SQ.ContentRepo.recommend(i,3);if(r.length<3)lt3++;}
      for(const id of ['a-rayo-sol','c-cornea','m-nessie-foto','a-voynich','c-bluetooth','c-guillotina-1977','c-cemies'])out[id]=SQ.ContentRepo.recommend(SQ.ContentRepo.get(id),3).map(x=>x.id+' ['+x.cat+']');
      out.lt3=lt3;return out}""")
    print(json.dumps(r,ensure_ascii=False,indent=1));print('errores',errs)
    pg.goto('file://'+root+'/index.html#/articulo/a-rayo-sol');pg.wait_for_timeout(600)
    print('bloque',pg.locator('.reco .row, .reco a').count())
    b.close()
