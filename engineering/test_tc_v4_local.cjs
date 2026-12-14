const fs=require('fs'),assert=require('node:assert/strict'),vm=require('vm');
const code=fs.readFileSync('TimeClock.html','utf8').split('<script>')[1].split('</script>')[0];
const data=new Map(),els=new Map();function elem(){return {value:'',children:[],files:[],textContent:'',disabled:false,classList:{toggle(){}},append(...a){this.children.push(...a);if(!this.value&&a[0]?.value)this.value=a[0].value},replaceChildren(...a){this.children=a;this.value=''},addEventListener(k,f){this[k]=f}}}
const doc={getElementById:k=>{if(!els.has(k))els.set(k,elem());return els.get(k)},querySelectorAll:()=>[],createElement:elem,documentElement:{},visibilityState:'visible'};
const storage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,String(v)),removeItem:k=>data.delete(k)};
const ctx={document:doc,localStorage:storage,window:{addEventListener(){}},crypto:globalThis.crypto,TextEncoder,Intl,Date,console,setInterval(){},setTimeout(){},confirm:()=>true,location:{protocol:'http:',hostname:'127.0.0.1',href:''},assert};
const tests=`
let checks=0;function ok(x){assert.ok(x);checks++}function eq(a,b){assert.equal(a,b);checks++}
$('managerPin').value='123456';unlockManager();ok(managerOpen);$('employeeId').value='EMP-TEST-001';$('employeeName').value='Synthetic';$('schedule').value='09:00';$('employeePin').value='4321';saveEmp();eq(state.admin.audit.length,1);lockManager();ok(!managerOpen);
$('empSelect').value='EMP-TEST-001';$('staffPin').value='0000';doAttendance('IN');eq(state.seq,0);
function act(a){$('staffPin').value='4321';doAttendance(a)}act('IN');eq(state.seq,1);act('IN');eq(state.seq,1);$('breakReason').value='REST';act('BREAK_START');eq(state.seq,2);act('OUT');eq(state.seq,2);act('BREAK_END');eq(state.seq,3);act('OUT');eq(state.seq,4);act('OUT');eq(state.seq,4);const events=JSON.stringify(state.events);validateState(state);checks++;
$('managerPin').value='123456';unlockManager();$('planEmployee').value='EMP-TEST-001';$('planDate').value='2026-11-28';$('planType').value='SHIFT';$('planStart').value='09:00';$('planEnd').value='17:00';savePlan();eq(state.admin.plans.length,1);assert.throws(savePlan);checks++;
$('correctEvent').value=state.events[0].id;$('correctReason').value='Synthetic correction';requestCorrection();eq(state.admin.corrections.length,1);assert.throws(()=>{$('correctReason').value='again';requestCorrection()});checks++;$('correctionList').children[0].children[0].onclick();eq(state.admin.corrections[0].status,'REVIEWED');eq(JSON.stringify(state.events),events);eq(state.admin.audit.length,4);
$('handoff').onclick();eq(location.href,'SyncCenter.html?local=1');const ticket=JSON.parse(localStorage.getItem('BS_TC_LOCAL_HANDOFF_V4'));eq(ticket.digest,sha256(new TextEncoder().encode(ticket.body)));const snapshot=JSON.parse(ticket.body);eq(snapshot.seq,4);ok(!snapshot.manager&&!snapshot.employees.some(x=>x.pin));eq(JSON.stringify(snapshot.events),events);eq(state.syncLast.seq,4);
lang='en';eq(tr('تسجيل حضور الآن'),'Clock in');lang='so';eq(tr('تسجيل حضور الآن'),'Soo gal');
lockManager();assert.throws(savePlan);checks++;eq(JSON.stringify(JSON.parse(localStorage.getItem(KEY)).events),events);console.log(checks+' TC V4 mock DOM assertions PASS (not real browser)');
`;
vm.runInNewContext(code.replace(/\}\)\(\);\s*$/,tests+'})();'),ctx);
