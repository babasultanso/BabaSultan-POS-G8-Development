"""Read-only XLSX protection audit. No edits, no credentials, no cell values emitted."""
import argparse, hashlib, io, json, re, zipfile, xml.etree.ElementTree as ET
from pathlib import Path
N={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','p':'http://schemas.openxmlformats.org/package/2006/relationships'}
def enabled(el, key):
    return el is not None and el.get(key,'0').lower() in ('1','true')
def audit(data,name):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip(): raise ValueError('Invalid ZIP CRC')
        root=ET.fromstring(z.read('xl/workbook.xml')); rel=ET.fromstring(z.read('xl/_rels/workbook.xml.rels')); paths={r.get('Id'):r.get('Target') for r in rel}; styles=ET.fromstring(z.read('xl/styles.xml')); xfs=styles.find('m:cellXfs',N)
        unlocked={i for i,x in enumerate(xfs) if x.find('m:protection',N) is not None and x.find('m:protection',N).get('locked','1').lower() in ('0','false')}
        sheets=[]
        for s in root.findall('m:sheets/m:sheet',N):
            target=paths[s.get('{'+N['r']+'}id')]; target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            sh=ET.fromstring(z.read(target)); formulas=[c for c in sh.findall('m:sheetData/m:row/m:c',N) if c.find('m:f',N) is not None]; protection=sh.find('m:sheetProtection',N)
            free=[c.get('r') for c in formulas if int(c.get('s','0')) in unlocked]; protected=enabled(protection,'sheet')
            protected_ranges=sh.find('m:protectedRanges',N)
            sheets.append({'sheet':s.get('name'),'sheet_protection_enabled':protected,'formula_count':len(formulas),'unlocked_formula_style_count':len(free),'unlocked_formula_style_examples':free[:10],'protected_range_exceptions':len(protected_ranges) if protected_ranges is not None else 0})
        return {'file':name,'sha256':hashlib.sha256(data).hexdigest(),'sheets':len(sheets),'protected_sheets':sum(x['sheet_protection_enabled'] for x in sheets),'formula_count':sum(x['formula_count'] for x in sheets),'unlocked_formula_style_count':sum(x['unlocked_formula_style_count'] for x in sheets),'workbook_structure_locked':enabled(root.find('m:workbookProtection',N),'lockStructure'),'details':sheets,'limitation':'Static OOXML audit only: not an access test. Does not establish actual effective identity, permission, range exceptions, or password security.'}
def main():
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('-o','--output'); a=p.parse_args(); path=Path(a.source)
    if path.suffix.lower()=='.xlsx': results=[audit(path.read_bytes(),path.name)]
    else:
        with zipfile.ZipFile(path) as z:
            targets=[n for n in z.namelist() if re.search(r'(?:^|/)(clean|test)/(Payroll_Master|Restaurant_V8)\.xlsx$',n)]
            if not targets: raise ValueError('No clean/test core workbooks found')
            results=[audit(z.read(n),n) for n in targets]
    out=json.dumps(results,ensure_ascii=False,indent=2)
    if a.output: Path(a.output).write_text(out,encoding='utf-8')
    else: print(out)
if __name__=='__main__': main()
