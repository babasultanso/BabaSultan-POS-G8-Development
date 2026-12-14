// G7.2 SyncCenter review-copy logic; this is a node-level stub, not browser acceptance.
const fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const script=fs.readFileSync('SyncCenter.html','utf8').split('\n');
const a=script.findIndex(x=>x.startsWith('function posCleanField(')),b=script.findIndex(x=>x.startsWith("$('posLoad').onclick="));
assert.ok(a>=0&&b>a);
const source='source-sha';let limit=100;
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const dateSerial=d=>Date.parse(d+'T00:00:00Z')/86400000+25569;
let workbook;
const base={Orders:[],SaleLines:[],Receipts:[],Accounts:[{A:'EVC-TEST-001',B:'EVC Test',C:'EVC Plus',D:'محفظة إلكترونية'},{A:'CASH-TEST-001',B:'Cash drawer TEST ONLY',C:'Cash',D:'صندوق نقدي'}],
 Products:[],RecipeVersions:[{B:'MANGO-JUICE',C:'V1',D:'MANGO',E:200,G:'معتمد'},
 {B:'MANGO-JUICE',C:'V1',D:'MILK',E:150,G:'معتمد'},
 {B:'MANGO-JUICE',C:'V1',D:'SUGAR',E:20,G:'معتمد'}],PrepUsage:[],LotIssues:[],FEFO_Review:[]};
const docs=()=>Object.fromEntries(Object.keys(base).map(x=>[x,{doc:{sheet:x},path:x+'.xml'}]));
const blank=(doc,start,end)=>{let used=new Set((workbook[doc.sheet]||[]).map(x=>x._row));return Array.from({length:Math.max(0,limit)},(_,i)=>start+i).filter(x=>x<=end&&!used.has(x));};
const {preview,posResolvePaymentAccount,posVerifyFormulaCoverage}=new Function('readXlsx','openPackage','requireProtectedImport','hashFile','sha256','blankRowsG6','location','TextEncoder','txt','dateSerial','findCell','nodes',
 script.slice(a,b).join('\n')+'\nreturn {preview:posPreview,posResolvePaymentAccount,posVerifyFormulaCoverage};')(
 async()=>workbook,async()=>({book:{},parts:docs()}),()=>true,async()=>source,x=>hash(x),blank,{port:'8766'},TextEncoder,v=>String(v??'').trim(),dateSerial,(doc,address)=>doc[address],c=>c?.formula?['f']:[]);
const order={id:'BSO-'+'A'.repeat(24),status:'DELIVERED',kind:'DINE_IN',cashier:'CASH-TEST',shift:'S1',
 source_hash:source,created:'2026-11-27T08:00:00+03:00',prepared_at:'2026-11-27T08:30:00+03:00',total_cents:600,
 lines:[{id:'BSL-'+'B'.repeat(20),sku:'MANGO-JUICE',qty:2,price_cents:300,recipe_version:'V1',
 recipe:[{ingredient:'MANGO',qty:200},{ingredient:'MILK',qty:150},{ingredient:'SUGAR',qty:20}]}],
 payments:[{id:'BSP-'+'C'.repeat(24),state:'VERIFIED',method:'EVC Plus',amount_cents:600,created:'2026-11-27T08:00:00+03:00',
 payer:'TEST',reference:'TEST-TXN',evidence:'TEST',verified_by:'MANAGER-TEST'}]};
const p1={prep_id:'G7-PREP-'+'1'.repeat(20),order_id:order.id,line_id:order.lines[0].id,ingredient:'MANGO',qty_per_unit:'200',prepared_units:'2',consumed_qty:'400',unit_cost:'0.002',consumed_cost:'0.8',prep_date:'2026-11-27',prepared_at:order.prepared_at,state:'PENDING_REVIEW'};
const p2={...p1,prep_id:'G7-PREP-'+'2'.repeat(20),ingredient:'MILK',qty_per_unit:'150',consumed_qty:'300',unit_cost:'0.002',consumed_cost:'0.6'};
const p3={...p1,prep_id:'G7-PREP-'+'3'.repeat(20),ingredient:'SUGAR',qty_per_unit:'20',consumed_qty:'40',unit_cost:'0.001',consumed_cost:'0.04'};
const issue=(id,prep,ingredient,lot,qty,cost)=>({issue_id:'G7-ISS-'+id.repeat(24),prep_id:prep.prep_id,order_id:order.id,line_id:order.lines[0].id,
 ingredient,lot_id:lot,qty:String(qty),unit_cost:String(cost),amount:String(qty*cost),issue_date:'2026-11-27',sync_state:'LOCAL',
 lot_code:lot,expiry_date:'2027-03-31',received_date:'2026-11-01',fefo_exception_required:false});
const payloadBody={schema:'BS-G7-POS-SNAPSHOT-1',mode:'test',catalog_hash:'CATALOG-V1',source_sha256:source,orders:[{...order,catalog_hash:'CATALOG-V1'}],inventory:{prep_usage:[p1,p2,p3],
 lot_issues:[issue('1',p1,'MANGO','LOT-MANGO-001',400,.002),issue('2',p2,'MILK','LOT-MILK-001',300,.002),issue('3',p3,'SUGAR','LOT-SUGAR-001',40,.001)]}};
const canonical=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const payload=body=>({snapshot:body,sha256:hash(new TextEncoder().encode(canonical(body)))});
const reset=()=>workbook=structuredClone(base);
const materialize=(plan)=>{
 reset();
 for(let n of Object.keys(plan.collections))for(let [i,item] of plan.collections[n].entries())workbook[n].push({...item.values,_row:5+i});
 for(let n of Object.keys(plan.updates))for(let item of plan.updates[n]){let row=workbook[n].find(x=>x.A===item.id);Object.assign(row,item.values);}
 return workbook;
};
(async()=>{
 let count=0;
 assert.equal(posResolvePaymentAccount(base.Accounts,' Ca\u200Bsh ').A,'CASH-TEST-001');count++;
 assert.equal(posResolvePaymentAccount(base.Accounts,'EVC Plus').A,'EVC-TEST-001');count++;
 assert.throws(()=>posResolvePaymentAccount([...base.Accounts,{A:'CASH-TEST-002',B:'dup',C:'Cash',D:'Cash'}],'Cash'),/ambiguous/);count++;
 assert.throws(()=>posResolvePaymentAccount([{A:'EVC-001',B:'Wallet',C:'Cash',D:'Wallet'}],'Cash'),/non-cash/);count++;
 assert.throws(()=>posResolvePaymentAccount([{A:'EVC-001',B:'Wallet',C:'Cash',D:'Wallet'},{A:'CASH-002',B:'dup',C:'\u200BCash',D:'Cash'}],'Cash'),/ambiguous/);count++;
 const formulaDoc=Object.fromEntries([1,2].flatMap(r=>[...'FGHIJK'.split(''),...'IKL'.split(''),...'CDEFJK'.split('')].map(c=>[c+r,{formula:true}])));
 assert.equal(posVerifyFormulaCoverage(formulaDoc,[1,2],'FGHIJK'),12);count++;
 assert.throws(()=>posVerifyFormulaCoverage({...formulaDoc,F2:{formula:false}},[1,2],'FGHIJK'),/formulas missing/);count++;

 // Inventory-only workbook revision after a frozen POS sale is safe only if the product catalog is unchanged.
 reset();const inventoryOnly=structuredClone(payloadBody);inventoryOnly.orders[0].source_hash='older-source-sha';
 let p=await preview({},payload(inventoryOnly));
 assert.match(p.findings.map(x=>x.excel||'').join(' '),/FROZEN CATALOG HASH MATCHED/);count++;
 reset();const changedCatalog=structuredClone(inventoryOnly);changedCatalog.catalog_hash='CATALOG-V2';
 await assert.rejects(preview({},payload(changedCatalog)),/تغير كتالوج المنتجات/);count++;
 reset();const wrongWorkbook=structuredClone(payloadBody);wrongWorkbook.source_sha256='not-the-selected-file-sha';
 await assert.rejects(preview({},payload(wrongWorkbook)),/الملف المختار لا يطابق أحدث نسخة V8/);count++;
 reset();p=await preview({},payload(payloadBody));
 assert.deepEqual(p.need,{Orders:1,SaleLines:1,Receipts:1,PrepUsage:3,LotIssues:3,FEFO_Review:3});count++;
 assert.equal(p.collections.Orders[0].values.E,'قيد التحضير');count++;
 assert.equal(p.collections.SaleLines[0].values.F,'مباع');count++;
 assert.equal(p.collections.PrepUsage[0].values.L,dateSerial('2026-11-27'));count++;
 assert.ok(p.collections.LotIssues.every(x=>x.values.J==='معلق'));count++;
 assert.ok(p.collections.FEFO_Review.every(x=>Object.keys(x.values).length===1&&x.values.A===x.id));count++;
 assert.deepEqual(p.aligned.slice(0,3),[5,6,7]);count++;
 assert.equal(p.receipts,1);count++;

 // Existing PLACED → KITCHEN/DELIVERED rows advance only workflow status in the copy.
 reset();workbook.Orders=[{A:order.id,C:'صالة',D:'CASH-TEST',E:'جديد',_row:10}];
 workbook.SaleLines=[{A:order.lines[0].id,B:order.id,C:'MANGO-JUICE',D:2,E:3,F:'بانتظار التحضير',O:'V1',_row:20}];
 p=await preview({},payload(payloadBody));
 assert.equal(p.updates.Orders[0].values.E,'قيد التحضير');count++;
 assert.equal(p.updates.SaleLines[0].values.F,'مباع');count++;

 // Exact reimport is idempotent and does not require duplicate stock/FEFO rows.
 reset();p=await preview({},payload(payloadBody));materialize(p);p=await preview({},payload(payloadBody));
 assert.ok(Object.values(p.need).every(x=>x===0));count++;
 assert.equal(p.ordersUpdated+p.linesUpdated,0);count++;

 // Prepared cancellation review remains stock-consumed and creates no fresh receipt.
 const cancelled={...payloadBody,orders:[{...order,status:'CANCEL_REVIEW',payments:order.payments}]};
 reset();p=await preview({},payload(cancelled));
 assert.equal(p.collections.Orders[0].values.E,'قيد التحضير');count++;
 assert.equal(p.collections.SaleLines[0].values.F,'تالف بعد التحضير');count++;
 assert.equal(p.need.Receipts,0);count++;
 assert.equal(p.need.LotIssues,3);count++;

 // Unprepared cancellation is a review-only event; it must not manufacture preparation rows.
 const noPrep={...payloadBody,orders:[{...order,status:'CANCEL_REVIEW',prepared_at:null,payments:order.payments}],inventory:{prep_usage:[],lot_issues:[]}};
 reset();p=await preview({},payload(noPrep));
 assert.equal(p.need.Orders,0);assert.equal(p.need.PrepUsage,0);count++;
 assert.match(p.findings[0].inventory,/NO PREPARATION EVENT/);count++;

 // Tampered quantity and misaligned FEFO review fail closed.
 reset();const badQty=structuredClone(payloadBody);badQty.inventory.lot_issues[0].qty='399';
 await assert.rejects(preview({},payload(badQty)),/amount\/cost mismatch|do not fully reconcile|LotIssues/);count++;
 reset();const badExisting=structuredClone(payloadBody);let firstIssue=badExisting.inventory.lot_issues[0];
 workbook.LotIssues=[{A:firstIssue.issue_id,C:'تحضير',D:firstIssue.prep_id,E:firstIssue.lot_id,G:400,H:0.002,J:'معلق',_row:5}];
 workbook.FEFO_Review=[{A:'WRONG-ID',_row:5}];
 await assert.rejects(preview({},payload(badExisting)),/تعارض LotIssue موجود|FEFO_Review/);count++;

 // Capacity is checked before creating any review copy.
 reset();limit=2;
 await assert.rejects(preview({},payload(payloadBody)),/السعة غير كافية/);count++;
 console.log(count+' G7.2 POS→V8 FEFO review-copy assertions PASS (Node stub; not browser acceptance)');
})().catch(e=>{console.error(e);process.exitCode=1});
