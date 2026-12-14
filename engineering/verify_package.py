"""Read-only integrity and core protection checks for an extracted G6.6 package."""
from pathlib import Path
import hashlib,sys,zipfile
import openpyxl

root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parent
lines=(root/'SHA256SUMS.txt').read_text().splitlines()
for line in lines:
    sha,rel=line.split('  ',1)
    p=root/rel
    assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==sha,rel
for kind in ('clean','test'):
    for name,expected in [('Restaurant_V8',50),('Payroll_Master',28)]:
        p=root/kind/(name+'.xlsx')
        assert zipfile.ZipFile(p).testzip() is None
        w=openpyxl.load_workbook(p,read_only=False)
        assert len(w.sheetnames)==expected and w.security.lockStructure
        assert all(s.protection.sheet for s in w)
        assert sum(c.data_type=='f' and not c.protection.locked for s in w for row in s for c in row)==0
        if expected==50:
            assert sum(len(s.tables) for s in w)==32 and sum(len(s._charts) for s in w)==2
            assert w['Payroll']['L1204'].protection.locked and not w['Payroll']['A1204'].protection.locked
            assert w['Payments']['H3604'].protection.locked and not w['Payments']['G3604'].protection.locked
        else:
            assert w['Payroll']['R1204'].protection.locked and not w['Payroll']['A1204'].protection.locked
            assert w['PayrollPayments']['J3604'].protection.locked
print('PASS: SHA256, ZIP CRC, 78 protected sheets per pair, structure, formulas and boundary locks')
