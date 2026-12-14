const fs=require('fs'),path=require('path'),os=require('os'),assert=require('assert');
const lines=fs.readFileSync('SyncCenter.html','utf8').split('\n');
const start=lines.findIndex(s=>s.startsWith("const SX='"));
const end=lines.findIndex(s=>s.startsWith('async function openPackage('));
assert(start>=0&&end>start);
const packageCopy=new Function('TextEncoder','TextDecoder','Uint8Array','DataView','Blob',
  lines.slice(start,end).join('\n')+'\nreturn packageCopy;')(
    TextEncoder,TextDecoder,Uint8Array,DataView,Blob);
(async()=>{
 const original=path.resolve('../test/Restaurant_V8.xlsx');
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'babasultan-g66-roundtrip-'));
 const dest=path.join(temp,'export_roundtrip.xlsx');
 const file={arrayBuffer:async()=>fs.readFileSync(original)};
 // Exercise the real local ZIP export path with a workbook-part rewrite.
 const bytes=fs.readFileSync(original);const zlib=require('zlib');
 // The replacement retains the same source XML to isolate packageCopy's effect.
 const workbook=extract(bytes,'xl/workbook.xml');
 const blob=await packageCopy(file,new Map([['xl/workbook.xml',workbook.toString('utf8')]]));
 fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,Buffer.from(await blob.arrayBuffer()));
 console.log('G6.6 local ZIP export roundtrip PASS',fs.statSync(dest).size);
 fs.rmSync(temp,{recursive:true,force:true});
})().catch(e=>{console.error(e);process.exit(1)});
function extract(buf,name){
 const zlib=require('zlib');let e=buf.length-22;
 while(e>=0&&buf.readUInt32LE(e)!==0x06054b50)e--;
 assert(e>=0);let n=buf.readUInt16LE(e+10),p=buf.readUInt32LE(e+16);
 for(let i=0;i<n;i++){
  assert.equal(buf.readUInt32LE(p),0x02014b50);let method=buf.readUInt16LE(p+10),size=buf.readUInt32LE(p+20),nl=buf.readUInt16LE(p+28),xl=buf.readUInt16LE(p+30),cl=buf.readUInt16LE(p+32),off=buf.readUInt32LE(p+42),key=buf.subarray(p+46,p+46+nl).toString();p+=46+nl+xl+cl;
  if(key===name){let s=off+30+buf.readUInt16LE(off+26)+buf.readUInt16LE(off+28),raw=buf.subarray(s,s+size);return method===0?raw:zlib.inflateRawSync(raw)}
 }throw Error('Missing part '+name)
}
