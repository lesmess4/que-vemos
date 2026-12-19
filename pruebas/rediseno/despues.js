const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const W=[320,360,390,430,1280];const out='/tmp/rd/shots/despues';require('fs').mkdirSync(out,{recursive:true});
const close=p=>p.evaluate(()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close()));
for(const w of W){const c=await b.newContext({viewport:{width:w,height:w>1000?800:780},isMobile:w<1000,hasTouch:w<1000,serviceWorkers:'block'});const p=await c.newPage();
 await p.goto('http://localhost:8002/');await p.waitForSelector('#grid .card',{timeout:20000});await p.waitForTimeout(1800);
 const s=async n=>p.screenshot({path:`${out}/${w}_${n}.png`});
 await s('casa_p');await p.click('.who [data-m=a]');await p.waitForTimeout(800);await s('casa_a');await p.click('.who [data-m=b]');await p.waitForTimeout(800);await s('casa_b');await p.click('.who [data-m=p]');await p.waitForTimeout(500);
 await p.click('#fbtn');await p.click('#dirsbtn');await p.waitForTimeout(3500);await s('directores');await p.goBack();await p.waitForTimeout(400);
 await p.click('#fbtn');await p.waitForTimeout(500);await s('filtros');await close(p);await p.waitForTimeout(300);
 await p.click('#feat .btn.light');await p.waitForTimeout(1800);await s('ficha');await p.evaluate(()=>scrollTo(0,900));await p.waitForTimeout(600);await s('ficha2');await p.goBack();await p.waitForTimeout(400);
 await p.click('#spin');await p.waitForTimeout(3500);await s('sorteo');await close(p);await p.waitForTimeout(300);
 await p.click('#sbtn');await p.fill('#aq','fauno');await p.waitForTimeout(3000);await s('buscador');await p.goBack();await p.waitForTimeout(300);
 await p.click('[data-s=cine]');await p.waitForTimeout(1800);await s('cines');await p.click('[data-s=nov]');await p.waitForTimeout(1000);await s('novedades');
 await c.close()}
await b.close()})().catch(e=>{console.error(String(e).slice(0,400));process.exit(1)});
