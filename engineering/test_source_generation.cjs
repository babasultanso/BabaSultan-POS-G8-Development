// Tests actual UI handler code in Node, using a minimal DOM and deferred operations.
// Not a browser or Excel calculation test.
const fs=require('fs'),assert=require('node:assert/strict');
const script=fs.readFileSync('SyncCenter.html','utf8').split('<script>')[1].split('</script>')[0];
const els=new Map();
function elem(){return {files:[],children:[],disabled:false,textContent:'',append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},addEventListener(k,fn){this[k]=fn}}}
const doc={getElementById(k){if(!els.has(k))els.set(k,elem());return els.get(k)},createElement:elem,createTextNode:t=>t};
const run=new Function('document','assert',script+`
return (async()=>{
 let checks=0,downloads=0;
 download=()=>downloads++;saveXlsx=()=>downloads++;
 const fake={name:'test.xlsx'}; $('v8').files=[fake]; $('payroll').files=[fake]; $('events').files=[{name:'events.json',text:async()=>'{"events":[]}'}];
 const r=()=>({source:{v8:{sha256:'hash'},payroll:{sha256:'hash'},events:{sha256:'hash'}},findings:[],daily:[],out:{salary:[[1]]}});
 const clear=()=>$('v8').change();
 report=r();v32Context={};render(report);const old=$('exports').children[0].children[0].onclick;old();assert.equal(downloads,1);checks++;
 clear();old();assert.equal(downloads,1);assert.equal($('exports').children.length,0);assert.equal($('dailyCsv').disabled,true);assert.equal($('copyV8').disabled,true);checks++;
 // Change while an asynchronous general read is outstanding.
 let release;readXlsx=()=>new Promise(res=>{release=res});let readers=[];readXlsx=()=>new Promise(res=>readers.push(res));hashFile=async()=> 'hash';inspectSync=()=>({findings:[],daily:[],out:{}});
 let job=$('run').onclick();clear();readers.forEach(res=>res({}));await job;assert.equal(report,null);assert.equal($('run32').disabled,true);checks++;
 // Unchanged sources: general scan succeeds.
 readXlsx=async()=>({});await $('run').onclick();assert.ok(report);assert.equal($('copyV8').disabled,true);checks++;
 inspectSync=()=>({findings:[],daily:[],out:{salary:[[1]],v8Payment:[]}});await $('run').onclick();assert.equal($('copyV8').disabled,false);checks++;
 // Change during incremental scan.
 readXlsx=()=>new Promise(res=>release=res);job=$('run32').onclick();clear();release({});await job;assert.equal(v32Batch,null);assert.equal($('snap32').disabled,true);checks++;
 // Source changed while V8 draft bytes were being produced.
 report=r();v32Context={};importV8DraftCopy=()=>new Promise(res=>release=res);job=$('copyV8').onclick();for(let i=0;i<10;i++)await Promise.resolve();clear();release({blob:{},salary:1,pay:0});await job;assert.equal(downloads,1);assert.equal($('copyV8').disabled,true);checks++;
 // Positive V8 branch still saves when unchanged (mock packaging only).
 report=r();v32Context={};importV8DraftCopy=async()=>({blob:{},salary:1,pay:0});await $('copyV8').onclick();assert.equal(downloads,2);checks++;
 // Payroll generation also refuses stale outputs.
 report=r();v32Context={payrollFile:fake,raw:{}};v32Batch={};importPayrollCopy=()=>new Promise(res=>release=res);job=$('copyPayroll').onclick();for(let i=0;i<10;i++)await Promise.resolve();clear();release({blob:{},days:1,sessions:1,events:2});await job;assert.equal(downloads,2);checks++;
 console.log(checks+'/9 source freshness UI-handler checks PASS (mock DOM)');
})()`);
run(doc,assert).catch(e=>{console.error(e);process.exitCode=1});
