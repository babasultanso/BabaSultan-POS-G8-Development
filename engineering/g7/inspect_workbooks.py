"""Read-only G7 comparison against the unpacked G66 source."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(sys.argv[1]).resolve()
XL = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def scan(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None, path
        root = ET.fromstring(z.read('xl/workbook.xml'))
        protected = root.find(XL+'workbookProtection')
        assert protected is not None and protected.get('lockStructure') in ('1','true')
        names = [s.get('name') for s in root.find(XL+'sheets')]
        sheets = [n for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml')]
        protection_count, formulas = 0, 0
        for name in sheets:
            sheet=ET.fromstring(z.read(name))
            g=sheet.find(XL+'sheetProtection')
            protection_count += g is not None and g.get('sheet') in ('1','true')
            formulas += sum(1 for _ in sheet.iter(XL+'f'))
        assert len(sheets) == len(names) == protection_count
        return {'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'sheets':len(sheets),'protected_sheets':protection_count,
                'formulas':formulas,
                'tables':len([n for n in z.namelist() if n.startswith('xl/tables/table') and n.endswith('.xml')]),
                'charts':len([n for n in z.namelist() if n.startswith('xl/charts/chart') and n.endswith('.xml')])}


result={}
for mode in ('clean','test'):
    for book in ('Restaurant_V8','Payroll_Master'):
        original=scan(SOURCE/mode/(book+'.xlsx'))
        new=scan(ROOT/mode/(book+'.xlsx'))
        assert original == new, (mode,book,'source changed')
        result[mode+'/'+book]={'original':original,'g7':new,'byte_identical':True}
assert result['test/Restaurant_V8']['g7']['sheets']==50
assert result['test/Payroll_Master']['g7']['sheets']==28
with zipfile.ZipFile(ROOT/'test/Restaurant_V8.xlsx') as z:
    workbook=ET.fromstring(z.read('xl/workbook.xml'))
    relationships=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    rel={r.get('Id'):r.get('Target') for r in relationships}
    sheetpaths={s.get('name'):rel[s.get(REL+'id')] for s in workbook.find(XL+'sheets')}
    def sheet(name):
        path=sheetpaths[name]
        return ET.fromstring(z.read(path.lstrip('/') if path.startswith('/') else 'xl/'+path))
    coa=sheet('COA');tb=sheet('TrialBalance')
    formula=next((c.find(XL+'f').text for c in tb.iter(XL+'c') if c.get('r')=='A19'),None)
    coa19=next((c for c in coa.iter(XL+'c') if c.get('r')=='A19'),None)
    result['coa_trial_balance']={'coa_row_19_empty':coa19 is None or not any(x.tag in (XL+'v',XL+'is') for x in coa19),
                                 'trial_balance_A19_formula':formula,
                                 'coa_sheet_protected':coa.find(XL+'sheetProtection') is not None,
                                 'online_recalculation_proven':False}
assert result['coa_trial_balance']['trial_balance_A19_formula']=='IF(COA!A19="","",COA!A19)'
target=ROOT/'reports/G7_WORKBOOK_INTEGRITY.json'
target.write_text(json.dumps(result,ensure_ascii=False,indent=2))
print('PASS: 4 original XLSX byte-identical; protection, formulas, charts, tables checked; TB A19 formula exists; Excel recalculation not run')
