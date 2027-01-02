// DOM stubs cover the shipped POS workflow; this is not browser/printer acceptance.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('../clean/POS.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const elements=new Map();
function el(id=''){return {id,value:'',textContent:'',className:'',hidden:false,disabled:false,dataset:{},children:[],options:[],append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},querySelectorAll(){return []},setAttribute(k,v){this[k]=v}}}
function get(id){if(!elements.has(id))elements.set(id,el(id));return elements.get(id)}
get('lang').value='en';get('kind').value='DINE_IN';get('kind').options=[el(),el(),el()];get('checkoutAmount').value='';get('shift').value='SHIFT-1';
let printed=0,requests=[],orders=[];
const product={sku:'MANGO-JUICE',name:'Mango',category:'Drinks',price_cents:300};
const report={orders:[],total_count:0,gross_cents:0,verified_cents:0,cancelled_count:0,has_more:false};
async function fetch(url,opts={}){
  const payload=opts.body?JSON.parse(opts.body):null;requests.push({url,payload});let body;
  if(url==='/api/me')body={id:'CASH',name:'Synthetic cashier',role:'Cashier',mode:'test'};
  else if(url==='/api/catalog')body={products:[product],catalog_hash:'CAT'};
  else if(url==='/api/pos/methods')body={methods:['Cash','EVC Plus']};
  else if(url==='/api/orders/history')body={...report,orders:[...orders]};
  else if(url==='/api/orders'&&opts.method==='POST'){body={...payload,id:'BSO-'+ 'A'.repeat(24),revision:1,cashier:'CASH',payment_state:'UNPAID',status:'PLACED',sync_state:'NEW',created:'2026-12-14T08:00:00+00:00',total_cents:300,remaining_cents:300,lines:[{id:'BSL-'+ 'B'.repeat(20),sku:product.sku,name:product.name,qty:1,price_cents:300}],payments:[]};orders=[body]}
  else if(url==='/api/orders')body={orders};
  else if(url.endsWith('/payments')){body={...orders[0],payments:[{id:'BSP-'+ 'C'.repeat(20),method:payload.method,amount_cents:payload.amount_cents,state:'RECORDED'}]};orders=[body]}
  else if(url==='/api/print/log'){body={id:'BSPRT-'+ 'D'.repeat(20),...payload};}
  else throw Error('Unexpected request '+url);
  return {ok:true,json:async()=>body};
}
const ctx=vm.createContext({document:{getElementById:get,querySelectorAll:()=>[],createElement:()=>el(),documentElement:{}},
  window:{print:()=>printed++},location:{href:''},fetch,crypto:{randomUUID:(()=>{let i=0;return()=>`SYNTHETIC-ID-${++i}`})()},
  localStorage:{getItem:()=>null,setItem(){}},Intl,Date,Number,Map,Set,Error,console,setTimeout,prompt:()=> 'test'});
vm.runInContext(script,ctx,{filename:'POS.html'});
(async()=>{
  await new Promise(r=>setTimeout(r,20));
  vm.runInContext("cart.set('MANGO-JUICE',1);renderCart()",ctx);
  get('checkoutMethod').value='Cash';get('checkoutAmount').value='3';
  await get('place').onclick();
  const create=requests.find(r=>r.url==='/api/orders'&&r.payload);
  const pay=requests.find(r=>r.url.endsWith('/payments'));
  assert.ok(create&&pay);assert.equal(create.payload.status,'PLACED');
  assert.equal(pay.payload.amount_cents,300);assert.ok(create.payload.idem);assert.ok(pay.payload.idem);
  assert.equal(vm.runInContext('selected.id',ctx),orders[0].id);
  assert.equal(get('kitchen').disabled,true);assert.equal(get('kitchenPrint').disabled,true);
  get('receipt').onclick();await new Promise(r=>setTimeout(r,10));
  assert.equal(printed,1);assert.ok(requests.some(r=>r.url==='/api/print/log'&&r.payload.outcome==='REQUESTED'));
  assert.equal(get('printFailed').disabled,false);
  await get('printFailed').onclick();assert.ok(requests.some(r=>r.url==='/api/print/log'&&r.payload.outcome==='FAILED'));
  assert.equal(get('kitchenPreview').disabled,false);await get('kitchenPreview').onclick();
  assert.equal(printed,2);assert.equal(orders[0].status,'PLACED');
  assert.ok(requests.some(r=>r.url==='/api/print/log'&&r.payload.kind==='KITCHEN_TEST'&&r.payload.outcome==='REQUESTED'));
  vm.runInContext("selected.status='KITCHEN';renderSelection()",ctx);assert.equal(get('kitchenPrint').disabled,false);
  console.log('POS DOM stub PASS: cart checkout, idempotency keys, pending payment guard, production kitchen guard, test-only unpaid kitchen preview, print request/failure audit (not browser acceptance)');
})().catch(e=>{console.error(e);process.exitCode=1});
