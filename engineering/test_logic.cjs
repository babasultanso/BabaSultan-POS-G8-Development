const fs=require('fs'), assert=require('assert'), crypto=require('crypto');
const lines=fs.readFileSync('SyncCenter.html','utf8').split('\n');
const raw=JSON.parse(fs.readFileSync('references/BabaSultan_G5_Synthetic_Sync_Events_TEST_ONLY.json'));
const result=JSON.parse(fs.readFileSync('references/BabaSultan_SYNC_REPORT(1).json'));
const {p,v}=JSON.parse(fs.readFileSync('test_fixture.json'));
const definition=(prefix)=>{const x=lines.find(s=>s.startsWith(prefix));assert.ok(x,'Missing '+prefix);return x};
const a=lines.findIndex(s=>s.startsWith('const V32_REASONS=')),b=lines.findIndex(s=>s.startsWith('const v32Headers='));
assert.ok(a>=0&&b>a);
const defs=[definition('const $='),definition('const dateSerial='),definition('const serialDay='),definition('function sha256('),...lines.slice(a,b)].join('\n');
const test=`
assert.equal(sha256(new TextEncoder().encode('abc')),crypto.createHash('sha256').update('abc').digest('hex'));
const r=v32Build(raw,result,p,v,null);
assert.equal(r.totals.existing,2);
assert.equal(r.totals.new,0);
const empty={...p,V31Events:[],V31Daily:[]};
const one=v32Build(raw,result,empty,v,null);
assert.equal(one.totals.new,2);
const repeat=v32Build(raw,result,empty,v,one.snapshot);
assert.equal(repeat.totals.repeat,2);
const modified=structuredClone(raw);modified.events[0].note='tampered';
assert.throws(()=>v32Build(modified,result,empty,v,one.snapshot),/تغير أو حذف/);
const erased=structuredClone(raw);erased.events.pop();erased.seq--;
assert.throws(()=>v32Build(erased,result,empty,v,one.snapshot),/تغير أو حذف/);
const duplicate=structuredClone(raw);duplicate.events[1].id=duplicate.events[0].id;
assert.throws(()=>v32Build(duplicate,result,empty,v,null),/تكرار/);
const secret=structuredClone(raw);secret.manager={pin:'SECRET'};
assert.throws(()=>v32Build(secret,result,empty,v,null),/PRIVATE/);
return {existing:r.totals.existing,new:one.totals.new,repeat:repeat.totals.repeat,tamper:'BLOCK',delete:'BLOCK',duplicate:'BLOCK',secret:'BLOCK'};
`;
console.log(JSON.stringify(new Function('raw','result','p','v','crypto','assert',defs+test)(raw,result,p,v,crypto,assert)));
// G6.6 inserted a protection guard; select definitions by name, not line number.
const capDefs=['function isInputBlank','function blankRowsG6','function freeRows','const eligibleG6','function capacityG6']
  .map(prefix=>lines.find(line=>line.startsWith(prefix))).join('\n');
const capTest=`
const nodes=(doc,tag)=>doc.cells||[];
const parts={V31Events:{doc:{cells:[]}},V31Sessions:{doc:{cells:[]}},V31Daily:{doc:{cells:[]}}};
const mk=(e,s,d)=>({rows:Array.from({length:d},(_,i)=>({status:'NEW_TEST',ids:Array(i===0?e:0).fill('x'),sessions:i===0?s:0}))});
assert.equal(capacityG6(parts,mk(19999,6199,3099)).ok,true);
assert.equal(capacityG6(parts,mk(20000,6200,3100)).ok,true);
assert.equal(capacityG6(parts,mk(20001,6200,3100)).ok,false);
assert.equal(capacityG6(parts,mk(20000,6201,3100)).ok,false);
assert.equal(capacityG6(parts,mk(20000,6200,3101)).ok,false);
return 'before/at/after: PASS';
`;
console.log(new Function('assert',capDefs+capTest)(assert));
