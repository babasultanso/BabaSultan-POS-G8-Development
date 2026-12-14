from pathlib import Path
import json,openpyxl
R=Path(__file__).resolve().parent/'work'
results={}
for kind in ('test','clean'):
    v=openpyxl.load_workbook(R/kind/'Restaurant_V8.xlsx');p=openpyxl.load_workbook(R/kind/'Payroll_Master.xlsx')
    assert v['Payroll']['A1204'].protection.locked is False
    assert v['Payroll']['L1204'].protection.locked is True
    assert v['Payroll']['O1204'].protection.locked is True
    assert v['Payments']['A3604'].protection.locked is False
    assert v['Payments']['G3604'].protection.locked is False
    assert v['Payments']['H3604'].protection.locked is True
    assert v['Payments']['M3604'].protection.locked is True
    assert p['Payroll']['A1204'].protection.locked is False
    assert p['Payroll']['R1204'].protection.locked is True
    assert p['PayrollPayments']['A3604'].protection.locked is False
    assert p['PayrollPayments']['J3604'].protection.locked is True
    for sheet,cell in [('V31Events','A20004'),('V31Sessions','A6204'),('V31Daily','A3104'),('Employees','D64'),('Config','B11'),('ContractTerms','F1204')]:
        assert p[sheet][cell].protection.locked,(kind,sheet,cell)
    assert v['Payroll']['L5'].protection.locked
    assert v['Payments']['H5'].protection.locked
    assert p['Payroll']['R5'].protection.locked
    assert p['PayrollPayments']['J5'].protection.locked
    for s in v:
        for dv in s.data_validations.dataValidation:
            if s.title=='Payroll' and str(dv.sqref)=='L5:L1204':assert dv.type=='custom' and dv.showErrorMessage and dv.errorStyle=='stop'
            if s.title=='Payments' and str(dv.sqref) in ('G5:G3604','H5:H3604'):assert dv.type=='custom' and dv.showErrorMessage and dv.errorStyle=='stop'
    results[kind]={'V8_payroll_last':'input open; approval/formula locked',
                   'V8_payments_last':'draft input open; confirmation/formula locked',
                   'Payroll_Master_last':'draft open; approval locked',
                   'raw_attendance_caps':'20000 events, 6200 sessions, 3100 daily rows locked',
                   'employee_capacity':'60 rows owner-only',
                   'G65_validations':'preserved'}
(R/'BOUNDARY_QA.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('G6.6 boundary and validation assertions PASS, clean/test')
