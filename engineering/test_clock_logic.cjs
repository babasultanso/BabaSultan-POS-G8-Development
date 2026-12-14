const fs=require('fs'),assert=require('assert');
const code=fs.readFileSync('TimeClock.html','utf8');
const chunk=code.slice(code.indexOf('const REASONS='),code.indexOf('const dailyHeaders='));
const run=new Function('assert',chunk+`
const e=(id,action,utc,reason)=>({kind:'attendance',id,action,utc,date:'2026-11-25',employeeId:'EMP-SYNTHETIC',shift:'ليل',schedule:'21:00',breakReason:reason});
const overnight=[e('1','IN','2026-11-25T18:00:00Z'),e('2','BREAK_START','2026-11-25T22:00:00Z','REST'),e('3','BREAK_END','2026-11-25T22:15:00Z','REST'),e('4','OUT','2026-11-26T03:00:00Z')];
let a=aggregateAttendance(overnight);assert.equal(a.issues.length,0);assert.equal(a.rows[0].workMs,8.75*3600000);assert.equal(a.rows[0].reasonMs.REST,900000);assert.equal(a.rows[0].sessions,1);
a=aggregateAttendance([overnight[0],e('5','IN','2026-11-25T18:02:00Z')]);assert.ok(a.issues.some(x=>x.includes('INVALID_TRANSITION')));
a=aggregateAttendance([e('6','OUT','2026-11-25T18:00:00Z')]);assert.ok(a.issues.some(x=>x.includes('INVALID_TRANSITION')));
a=aggregateAttendance([overnight[0],{...overnight[1],breakReason:'RESTROOM'},overnight[2]]);assert.ok(a.issues.some(x=>x.includes('INVALID_REASON')));
a=aggregateAttendance([overnight[0],{...overnight[1],id:'1'}]);assert.ok(a.issues.some(x=>x.includes('INVALID_EVENT')));
a=aggregateAttendance([overnight[0],overnight[3],e('7','IN','2026-11-26T03:05:00Z'),e('8','OUT','2026-11-26T04:00:00Z')]);assert.equal(a.rows[0].sessions,2);assert.ok(a.rows[0].flags.includes('GAP_REVIEW'));
return '6 clock transition/overnight cases PASS';
`);
console.log(run(assert));
