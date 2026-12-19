const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const res={};
for(const [n,u] of [['antes','http://localhost:8001/'],['después','http://localhost:8002/']]){const runs=[];
 for(let k=0;k<3;k++){const c=await b.newContext({viewport:{width:390,height:800},isMobile:true,serviceWorkers:'block'});const p=await c.newPage();const s=await c.newCDPSession(p);
  await s.send('Network.enable');await s.send('Network.setCacheDisabled',{cacheDisabled:true});await s.send('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:1.25e6,uploadThroughput:750e3/8});await s.send('Emulation.setCPUThrottlingRate',{rate:2});
  let bytes=0,img=0;s.on('Network.loadingFinished',e=>{bytes+=e.encodedDataLength});const t={};
  p.on('response',r=>{if(r.request().resourceType()==='image')img++});
  await p.addInitScript(()=>{window._lcp=0;new PerformanceObserver(l=>{for(const e of l.getEntries())window._lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true})});
  const t0=Date.now();await p.goto(u,{waitUntil:'commit'});try{await p.waitForFunction(()=>document.querySelectorAll('#grid .card').length>0,null,{timeout:60000,polling:200})}catch(e){console.log('timeout',n,k,await p.evaluate(()=>document.body.innerText.slice(0,200)))}t.cards=Date.now()-t0;await p.waitForTimeout(4000);
  t.lcp=Math.round(await p.evaluate(()=>window._lcp));t.mb=+(bytes/1e6).toFixed(2);t.img=img;
  const h=await p.evaluate(()=>{const t=performance.now();return new Promise(r=>{document.querySelector('.who [data-m=a]').click();requestAnimationFrame(()=>setTimeout(()=>r(performance.now()-t),0))})});t.cambio_perfil_ms=Math.round(h);
  runs.push(t);await c.close()}
 const med=k=>runs.map(r=>r[k]).sort((a,b)=>a-b)[1];res[n]={primeras_tarjetas_ms:med('cards'),lcp_ms:med('lcp'),mb_transferidos:med('mb'),imagenes:med('img'),cambio_perfil_ms:med('cambio_perfil_ms')}}
console.log(JSON.stringify(res,null,1));require('fs').writeFileSync('/tmp/rd/perf.json',JSON.stringify(res,null,1));await b.close()})();
