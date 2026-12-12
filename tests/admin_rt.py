import sys,json
from playwright.sync_api import sync_playwright
root=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome');pg=b.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('file://'+root+'/admin.html');pg.wait_for_timeout(800)
    r=pg.evaluate("""()=>{
      const t={h:'A',p:['uno','dos'],example:'ej x',src:[1,2],img:{src:'https://x/y.jpg',alt:'alt',credit:{artist:'Ana',license:'CC BY 4.0',page:'https://c/p'},caption:'pie'}};
      const {textToSections,sectionsToText,textToTimeline,timelineToText,textToConcepts,conceptsToText,allIssues}=SQA;const D=SQA.data();
      const rt=textToSections(sectionsToText([t,{h:'B',p:['tres']}]));
      const tl=textToTimeline(timelineToText([{y:'1896',t:'Guerra',src:[1]}]));
      const cs=textToConcepts(conceptsToText([{t:'Hemocianina',d:'Pigmento',id:'a-pulpo'}]));
      const canon=o=>JSON.stringify(o,(k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(x=>[x,v[x]])):v);let bad=0;for(const i of D.items.filter(i=>i.type==='articulo')){if(canon(textToSections(sectionsToText(i.sections)))!==canon(i.sections))bad++;}
      return {rt,tl,cs,bad,issues:allIssues().length}}""")
    print(json.dumps(r,ensure_ascii=False));print('errores',errs);b.close()
