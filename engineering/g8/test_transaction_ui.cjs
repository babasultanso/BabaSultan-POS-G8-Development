// Persistent browser attempt recovery with fake HTTP/SQLite state; not browser acceptance.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const html=fs.readFileSync(path.resolve(__dirname,'../../test/POS.html'),'utf8'),script=html.split('<script>')[1].split('</script>')[0];
const storage=new Map([['bs_pos_lang','en']]);
let uuidSerial=0;
const server={orders:new Map(),payments:new Map(),loseOrderReply:true,losePaymentReply:false,requests:[],serial:0};
function stable(x){return JSON.stringify(x,Object.keys(x).sort())}
function response(body){return {ok:true,json:async()=>body}}
function makeFetch(){return async function fetch(url,opts={}){
 const body=opts.body?JSON.parse(opts.body):null;server.requests.push({url,body});
 if(url==='/api/me')return response({id:'CASH-UI',name:'Synthetic cashier',role:'Cashier'});
 if(url==='/api/catalog')return response({products:[{sku:'MANGO-JUICE',name:'Mango',category:'Drinks',price_cents:300}],catalog_hash:'CAT-UI'});
 if(url==='/api/pos/methods')return response({methods:['Cash','EVC Plus']});
 if(url==='/api/orders/history')return response({orders:[...server.orders.values()],total_count:server.orders.size,gross_cents:0,verified_cents:0,cancelled_count:0,has_more:false});
 if(url==='/api/orders'&&opts.method==='POST'){
   let order=server.orders.get(body.idem);
   if(order){if(stable(order.request)!==stable(body))throw Error('409 idempotency conflict');}
   else{server.serial++;order={id:'BSO-'+String(server.serial).padStart(24,'0'),idem:body.idem,request:body,status:'PLACED',payment_state:'UNPAID',sync_state:'NEW',created:'2026-12-14T08:00:00+00:00',kind:body.kind,shift:body.shift,cashier:'CASH-UI',catalog_hash:body.catalog_hash,total_cents:300,remaining_cents:300,lines:[{id:'BSL-'+String(server.serial).padStart(20,'0'),sku:'MANGO-JUICE',name:'Mango',qty:body.lines[0].qty,price_cents:300}],payments:[]};server.orders.set(body.idem,order)}
   if(server.loseOrderReply){server.loseOrderReply=false;throw Error('simulated lost HTTP response after commit')}
   return response({...order});
 }
 if(url.startsWith('/api/operations/')){const idem=decodeURIComponent(url.slice('/api/operations/'.length)),order=server.orders.get(idem);return response(order?{found:true,idem,state:order.payments.length?'PAYMENT_REQUIRES_VERIFICATION':'PAYMENT_PENDING',lifecycle:['ORDER_CREATED','PAYMENT_PENDING'],next_action:'RECORD_PAYMENT',order:{...order}}:{found:false,idem,state:'NOT_FOUND',lifecycle:[],next_action:'RETRY_SAME_KEY'})}
 const payMatch=url.match(/^\/api\/orders\/(.+)\/payments$/);
 if(payMatch){const order=[...server.orders.values()].find(x=>x.id===payMatch[1]);if(!order)throw Error('404 order');let prior=server.payments.get(body.idem);if(prior){if(stable(prior.request)!==stable(body)||prior.orderId!==order.id)throw Error('409 payment key conflict')}
   else{server.serial++;prior={id:'BSP-'+String(server.serial).padStart(24,'0'),orderId:order.id,idem:body.idem,request:body,method:body.method,amount_cents:body.amount_cents,state:'RECORDED'};server.payments.set(body.idem,prior);order.payments.push(prior)}
   if(server.losePaymentReply){server.losePaymentReply=false;throw Error('simulated lost payment response after commit')}
   return response({...order});
 }
 if(url==='/api/orders')return response({orders:[...server.orders.values()]});
 throw Error('Unexpected request '+url);
}}
function element(id=''){return {id,value:'',textContent:'',className:'',hidden:false,disabled:false,dataset:{},children:[],options:[],append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},querySelectorAll(){return []},setAttribute(k,v){this[k]=v}}}
function context(){const els=new Map();function get(id){if(!els.has(id))els.set(id,element(id));return els.get(id)}
 get('lang').value='en';get('kind').value='DINE_IN';get('kind').options=[element(),element(),element()];get('shift').value='SHIFT-UI';get('checkoutAmount').value='';
 const localStorage={getItem:k=>storage.has(k)?storage.get(k):null,setItem:(k,v)=>storage.set(k,String(v)),removeItem:k=>storage.delete(k)};
 const ctx=vm.createContext({document:{getElementById:get,querySelectorAll:()=>[],createElement:()=>element(),documentElement:{}},window:{print(){}},location:{href:''},fetch:makeFetch(),crypto:{randomUUID:()=>`synthetic-uuid-${++uuidSerial}`},localStorage,Intl,Date,Number,Map,Set,Error,console,setTimeout,prompt:()=> 'synthetic'});
 vm.runInContext(script,ctx,{filename:'test/POS.html'});return {ctx,get};}
const wait=()=>new Promise(r=>setTimeout(r,25));
(async()=>{
 let ui=context();await wait();vm.runInContext("cart.set('MANGO-JUICE',1);renderCart()",ui.ctx);ui.get('checkoutMethod').value='Cash';ui.get('checkoutAmount').value='3';ui.get('checkoutPayer').value='DO-NOT-PERSIST';ui.get('checkoutEvidence').value='PRIVATE-EVIDENCE';
 await ui.get('place').onclick();assert.equal(server.orders.size,1);assert.equal(server.payments.size,0);
 const saved=JSON.parse(storage.get('bs_pos_pending_sale_v1'));assert.equal(saved.type,'checkout');assert.equal(saved.orderPayload.idem,saved.orderKey);assert.ok(saved.paymentKey);assert.ok(!storage.get('bs_pos_pending_sale_v1').includes('PRIVATE-EVIDENCE'));
 ui=context();await wait();assert.equal(ui.get('recoveryPanel').hidden,false);assert.equal(ui.get('place').disabled,true);const recoverySaved=JSON.parse(storage.get('bs_pos_pending_sale_v1'));const recoveryLines=ui.get('lines').children;assert.equal(recoveryLines.length,1);const recoveryControls=recoveryLines[0].children[1];assert.equal(recoveryControls.children[0].disabled,true,'quantity input must be locked during recovery');assert.equal(recoveryControls.children[1].disabled,true,'remove button must be locked during recovery');recoveryControls.children[0].value='99';recoveryControls.children[0].onchange();recoveryControls.children[1].onclick();assert.deepEqual(JSON.parse(storage.get('bs_pos_pending_sale_v1')).orderPayload,recoverySaved.orderPayload,'recovery payload must remain unchanged');assert.equal(JSON.stringify(vm.runInContext('[...cart]',ui.ctx)),JSON.stringify([['MANGO-JUICE',1]]),'visible cart must remain aligned with the persisted recovery payload');await ui.get('restorePrevious').onclick();
 assert.equal(server.orders.size,1);assert.equal(server.payments.size,1);assert.equal(storage.has('bs_pos_pending_sale_v1'),false);
 const first=[...server.orders.values()][0];vm.runInContext("cart.set('MANGO-JUICE',1);renderCart()",ui.ctx);ui.get('checkoutAmount').value='3';ui.get('checkoutMethod').value='Cash';await ui.get('place').onclick();assert.equal(server.orders.size,2);assert.notEqual([...server.orders.values()][1].idem,first.idem);
 const second=[...server.orders.values()][1];vm.runInContext(`selected=orders.find(x=>x.id==='${second.id}');renderSelection()`,ui.ctx);ui.get('amount').value='1';ui.get('method').value='Cash';server.losePaymentReply=true;await ui.get('record').onclick();assert.equal(server.payments.size,3);const paymentAttempt=JSON.parse(storage.get('bs_pos_pending_sale_v1'));assert.equal(paymentAttempt.type,'payment');
 ui=context();await wait();await ui.get('restorePrevious').onclick();assert.equal(server.orders.size,2);assert.equal(server.payments.size,3);assert.equal(storage.has('bs_pos_pending_sale_v1'),false);
 // Static UI contract checks: these complement (but do not replace) real-browser UAT.
 const sourceScript=html.split('<script>')[1].split('</script>')[0];
 const dataKeys=[...new Set([...html.matchAll(/\bdata-key="([^"]+)"/g)].map(m=>m[1]))];
 const dictionaries=vm.runInContext("({ar:Object.keys(words.ar),so:Object.keys(words.so),en:Object.keys(words.en)})",ui.ctx);
 for(const language of ['ar','so','en']){
   for(const key of dataKeys)assert.ok(dictionaries[language].includes(key),language+' missing visible data-key translation: '+key);
 }
 const recoveryKeys=vm.runInContext("({ar:Object.keys(recoveryWords.ar),so:Object.keys(recoveryWords.so),en:Object.keys(recoveryWords.en)})",ui.ctx);
 for(const language of ['so','en'])assert.equal(JSON.stringify(recoveryKeys.ar.slice().sort()),JSON.stringify(recoveryKeys[language].slice().sort()),'recovery translation keys must match for '+language);
 const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
 assert.equal(ids.length,new Set(ids).size,'HTML IDs must be unique');
 assert.ok(sourceScript.includes('i.disabled=Boolean(pendingSale)'),'cart quantity must lock during pending recovery');
 assert.ok(sourceScript.includes('b.disabled=Boolean(pendingSale)'),'cart removal must lock during pending recovery');
 assert.equal((sourceScript.match(/window\.print\(\)/g)||[]).length,1,'printing must remain behind the explicit print action');
 assert.ok(html.includes('@media(max-width:1023px)'),'tablet/mobile breakpoint must remain present');
 assert.ok(html.includes('@media(max-width:600px)'),'small-screen breakpoint must remain present');
 assert.ok(html.includes('.browse{grid-column:1;grid-row:1}')&&html.includes('.cart-panel{grid-column:2;grid-row:1}'),'desktop products-left/cart-right contract must remain present');
 assert.ok(html.includes('.browse{grid-row:1}.cart-panel{grid-row:2}'),'mobile products-first/cart-second contract must remain present');
 console.log('G8.20 POS DOM recovery PASS: lost order response, reload restore, stable order/payment UUIDs, no duplicate records, new sale isolation, manual payment recovery, no payer/evidence in localStorage. Browser/hardware UAT not covered.');
})().catch(e=>{console.error(e);process.exitCode=1});







