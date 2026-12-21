const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out='/tmp/rd/final';
const close=p=>p.evaluate(()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close()));
for(const w of [390,1280]){const m=w<1000;const c=await b.newContext({viewport:{width:w,height:m?844:820},deviceScaleFactor:2,isMobile:m,hasTouch:m,serviceWorkers:'block'});const p=await c.newPage();
 await p.goto('http://localhost:8002/?qvtest');await p.waitForSelector('#grid .card',{timeout:25000});await p.waitForTimeout(3500);
 const ext=await p.evaluate(()=>[...document.images].filter(i=>/image\.tmdb\.org/.test(i.src)).length);console.log(w,'imgs tmdb',ext);
 const s=async n=>{await p.waitForTimeout(1200);await p.screenshot({path:`${out}/${w}_${n}.jpg`,type:'jpeg',quality:85})};
 await s('1_inicio');
 await p.click('#fbtn');await p.waitForTimeout(500);await s('2_filtros');await close(p);await p.waitForTimeout(300);
 await p.click('#feat .btn.light');await p.waitForTimeout(1500);await s('3_ficha');
 await p.evaluate(()=>document.querySelector('.refs').scrollIntoView({block:'center'}));await s('4_referencias');
 await p.evaluate(()=>{const {D,go}=__qv;go('film',D.find(x=>x.t==='Harlan County U.S.A.'))});await p.waitForTimeout(1200);
 await p.evaluate(()=>document.querySelector('.refs').scrollIntoView({block:'center'}));await s('5_referencia_sin_ficha');
 await p.goBack();await p.waitForTimeout(400);await p.goBack();await p.waitForTimeout(600);await p.evaluate(()=>scrollTo(0,0));
 await p.click('#spin');await p.waitForTimeout(4500);await s('6_sorteo');await close(p);await p.waitForTimeout(300);
 await p.click('[data-s=cine]');await p.waitForTimeout(2500);await s('7_cartelera');
 await c.close()}
await b.close()})().catch(e=>{console.error(String(e).slice(0,400));process.exit(1)});
