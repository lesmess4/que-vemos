// «Según el ánimo». NEW = esta rama (8002), ANTES = web publicada (8003). Uso: NODE_PATH=$(npm root -g) node pruebas/animos/tests.js
const {chromium}=require('playwright');
const NEW='http://localhost:8002/',ANTES='http://localhost:8003/';
const R=[];let B;const ok=(c,m)=>{if(!c)throw new Error(m||'condición falsa')};
async function T(n,f){try{const r=await f();R.push([n,'OK',r||''])}catch(e){R.push([n,'FALLO',String(e.message||e).split('\n')[0].slice(0,300)])}}
async function open(o={}){const c=await B.newContext({viewport:{width:o.w||390,height:844},isMobile:true,hasTouch:true,serviceWorkers:'block',locale:'es-ES',timezoneId:'Europe/Madrid'});
 if(o.st)await c.addInitScript(s=>{if(!sessionStorage.getItem('_i')){localStorage.setItem('qvn',s);sessionStorage.setItem('_i','1')}},JSON.stringify(o.st));
 for(const [u,h] of Object.entries(o.route||{}))await c.route(u,h);
 const p=await c.newPage();p._e=[];p.on('pageerror',e=>p._e.push(e.message));p._r=[];p.on('request',q=>p._r.push(q.url()));
 await p.goto((o.url||NEW)+'?qvtest');await p.waitForFunction(()=>document.querySelector('#feat h1')||document.getElementById('anp')?.hidden===false,null,{timeout:20000});return p}
const fin=async p=>{ok(!p._e.length,'errores JS: '+p._e.join());await p.context().close()};
const elegir=async(p,id)=>{await p.click('#lan');await p.click(`[data-an=${id}]`);await p.waitForSelector('#feat h1')};
(async()=>{B=await chromium.launch();
await T('Sin tocar la pestaña: misma portada y orden que la web publicada, y animos.json no se descarga',async()=>{for(const m of 'pab'){const a=await open({st:{mode:m}}),b=await open({st:{mode:m},url:ANTES});
 const f=p=>p.$$eval('#feat h1,#grid .card .tl',x=>x.map(e=>e.textContent));const x=await f(a),y=await f(b);ok(x.length===50&&JSON.stringify(x)===JSON.stringify(y),m);ok(!a._r.some(u=>u.includes('animos.json')));await fin(a);await b.context().close()}});
await T('Carta: 33 ánimos en 7 grupos, sin películas ni herramientas',async()=>{const p=await open();await p.click('#lan');await p.waitForSelector('[data-an]');
 const r=await p.evaluate(()=>[document.querySelectorAll('[data-an]').length,document.querySelectorAll('#anp .lab').length,document.getElementById('tools').hidden,document.getElementById('feat').hidden,document.querySelectorAll('#grid li').length,document.querySelector('#anp h2').textContent]);
 ok(JSON.stringify(r)===JSON.stringify([33,7,true,true,0,'¿Qué os apetece?']),JSON.stringify(r));await p.click('[data-m=b]');await p.click('#lan');ok(await p.textContent('#anp h2')==='¿Qué te apetece?');await fin(p)});
await T('Cada ánimo y perfil: solo pelis del ánimo, disponibles, no vistas, sin concierto, por nota prevista descendente',async()=>{let min=999,q='';for(const m of 'pab'){const p=await open({st:{mode:m}});await p.click('#lan');await p.waitForSelector('[data-an]');
 const ids=await p.$$eval('[data-an]',b=>b.map(x=>x.dataset.an));for(const id of ids){await p.click(`[data-an=${id}]`);
  const e=await p.evaluate(([id,m])=>{const a=__qv.AN.g.flatMap(g=>g[1]).find(x=>x[0]===id),S=new Set(a[2].map(i=>__qv.AN.u[i])),L=__qv.LR,k={p:'p',a:'a',b:'b'}[m],P=new Set(JSON.parse(localStorage.qvn).v[m].P);
   return {n:L.length,bad:L.filter(r=>!S.has(r.u)||!r.sp.some(x=>P.has(x))||r.cc||(m!=='b'&&r.va!=null)||(m!=='a'&&r.vb!=null)).length,ord:L.every((r,i)=>!i||L[i-1][k]>=r[k]),t:document.getElementById('anbt').textContent===(m==='p'?a[1]:a[1].replace(/\bnos\b/g,'me'))}},[id,m]);
  ok(e.n>0&&!e.bad&&e.ord&&e.t,m+' '+id+' '+JSON.stringify(e));if(e.n<min){min=e.n;q=m+' '+id}await p.click('#anb')}await fin(p)}return `mínimo ${min} títulos (${q})`});
await T('Filtros, duración, sorteo, ficha y volver funcionan dentro del ánimo',async()=>{const p=await open();await elegir(p,'miedo');const n=await p.evaluate(()=>__qv.LR.length);await p.selectOption('#dur','100');
 const c=await p.evaluate(()=>[__qv.LR.length,__qv.LR.every(r=>r.m<=100)]);ok(c[0]<n&&c[0]>0&&c[1],JSON.stringify(c));await p.click('#fbtn');ok(await p.isHidden('#ordl'));await p.click('#fok');
 await p.click('#spin');await p.waitForTimeout(300);ok((await p.textContent('#rdk')).includes('Pasar miedo de verdad'));await p.click('#rd [data-close]');await p.waitForTimeout(200);
 await p.click('#feat .btn');await p.waitForSelector('.film');await p.click('[data-back]');await p.waitForSelector('#feat h1');ok(await p.textContent('#anbt')==='Pasar miedo de verdad');await fin(p)});
await T('Cambiar vuelve a la carta; otra lente o sección no arrastra el ánimo; cada perfil guarda el suyo',async()=>{const p=await open();await elegir(p,'llorar');await p.click('[data-m=a]');ok(await p.isHidden('#anb'));await p.click('[data-m=p]');ok(await p.textContent('#anbt')==='Llorar a gusto');
 await p.click('[data-s=cine]');await p.waitForTimeout(500);ok(await p.isHidden('#anb')&&await p.isVisible('#tools'));await p.click('[data-s=casa]');ok(await p.isVisible('#anb'));await p.click('#anb');ok(await p.isVisible('#anp'));await p.click('#l0');ok(await p.isHidden('#anp')&&await p.isVisible('#feat h1')&&await p.isVisible('#tools'));await fin(p)});
await T('Recargar conserva el ánimo el mismo día; otro día sale la carta',async()=>{const p=await open();await elegir(p,'romcom');await p.reload();await p.waitForSelector('#feat h1');ok(await p.textContent('#anbt')==='Una comedia romántica');
 await p.evaluate(()=>{const s=JSON.parse(localStorage.qvn);s.v.p.ANI[1]='2026-01-01';localStorage.qvn=JSON.stringify(s)});await p.reload();await p.waitForSelector('[data-an]');ok(await p.isHidden('#anb'));await fin(p)});
await T('Pulsar un actor en la ficha sale del ánimo y filtra en todo el listado',async()=>{const p=await open();await elegir(p,'misterio');await p.click('#feat .btn');await p.click('.pq');await p.waitForSelector('#act button');ok(await p.isHidden('#anb')&&await p.getAttribute('#l0','aria-pressed')==='true');await fin(p)});
const off={'**/funciones.json':r=>r.fulfill({json:{animos:false}})},no={'**/funciones.json':r=>r.fulfill({status:404})};
await T('Desactivado o sin funciones.json: no hay pestaña y una sesión guardada en ánimos cae en «Para vosotros»',async()=>{for(const route of [off,no]){const p=await open({route,st:{mode:'p',v:{p:{pv:1,P:['Filmin'],LENS:'an',ANI:['miedo','2099-01-01']}}}});ok(await p.isHidden('#lan')&&await p.isVisible('#feat h1')&&await p.getAttribute('#l0','aria-pressed')==='true');await fin(p)}});
await T('Si animos.json falla: avisa y vuelve a «Para vosotros»',async()=>{const p=await open({route:{'**/animos.json':r=>r.fulfill({status:500})}});await p.click('#lan');await p.waitForSelector('#feat h1');ok((await p.textContent('#tt')).includes('ánimos'));await fin(p)});
await T('Sin desbordes horizontales (320–1280 px)',async()=>{for(const w of [320,360,390,430,768,1280]){const p=await open({w});const f=()=>p.evaluate(()=>[document.documentElement.scrollWidth<=innerWidth,document.getElementById('lens').scrollWidth<=document.getElementById('lens').clientWidth]);await p.click('#lan');await p.waitForSelector('[data-an]');const a=await f();await p.click('[data-an=malcuerpo]');const b=await f();ok([...a,...b].every(Boolean),w+' '+a+' '+b);await fin(p)}});
await B.close();for(const r of R)console.log(r[1].padEnd(6),r[0],r[2]?'— '+r[2]:'');console.log(R.filter(r=>r[1]==='OK').length+'/'+R.length)})();
