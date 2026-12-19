const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const W=[320,360,390,430,1280];const out='/tmp/rd/shots/antes';require('fs').mkdirSync(out,{recursive:true});
for(const w of W){const c=await b.newContext({viewport:{width:w,height:w>1000?800:780},deviceScaleFactor:1,isMobile:w<1000,hasTouch:w<1000});const p=await c.newPage();
 await p.goto('http://localhost:8001/');await p.waitForSelector('#grid .card',{timeout:20000});await p.waitForTimeout(1500);
 const s=async n=>p.screenshot({path:`${out}/${w}_${n}.png`});
 await s('casa_p');await p.click('.who [data-m=a]');await p.waitForTimeout(600);await s('casa_a');await p.click('.who [data-m=b]');await p.waitForTimeout(600);await s('casa_b');await p.click('.who [data-m=p]');
 await p.click('#lens [data-l=dir]');await p.waitForTimeout(3000);await s('directores');await p.click('#lens [data-l=""]');await p.waitForTimeout(400);
 await p.click('#fbtn');await p.waitForTimeout(500);await s('filtros');await p.evaluate(()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close()));
 await p.click('#hero [data-i="0"].btn');await p.waitForTimeout(1500);await s('ficha');await p.evaluate(()=>document.getElementById('fx').scrollTop=600);await p.waitForTimeout(300);await s('ficha2');await p.evaluate(()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close()));
 await p.click('#spin');await p.waitForTimeout(3500);await s('sorteo');await p.evaluate(()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close()));
 await p.click('#sbtn');await p.fill('#aq','fauno');await p.waitForTimeout(3000);await s('buscador');await p.evaluate(()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close()));
 await p.click('[data-s=cine]');await p.waitForTimeout(1500);await s('cines');await p.click('[data-s=nov]');await p.waitForTimeout(1000);await s('novedades');
 await c.close()}
await b.close()})().catch(e=>{console.error(String(e).slice(0,400));process.exit(1)});
