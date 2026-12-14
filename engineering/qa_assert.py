"""Assert only observed recalculated values, never source formula caches."""
import json
from pathlib import Path
import openpyxl

root=Path(__file__).parent/'qa'/'recalc'
def check(file,values):
    w=openpyxl.load_workbook(root/file,data_only=True,read_only=True)
    for sheet,addr,expect in values:
        got=w[sheet][addr].value
        if isinstance(expect,(int,float)):
            assert isinstance(got,(int,float)) and abs(got-expect)<0.001,(file,sheet,addr,got,expect)
        else:assert got==expect,(file,sheet,addr,got,expect)
    errors=[(s.title,c.coordinate,c.value) for s in w for row in s for c in row if c.data_type=='e']
    assert not errors,(file,errors[:10])
    return {'checks':len(values),'cached_formula_errors':0}

cases={
 'Payroll_Coverage_Test.xlsx':[('Payroll','W5',30),('Payroll','X5',30),('Payroll','AB5','OK'),('Payroll','I5',300),('Payroll','N5',313),('Payroll','S5','OK'),('G2Approvals','O5','OK'),('Payroll','S604','BLOCK'),('Payroll','S1204','BLOCK')],
 'Payroll_Partial_Test.xlsx':[('Payroll','W10',15),('Payroll','I10',145.16),('Payroll','AB10','OK'),('Payroll','S10','BLOCK')],
 'Payroll_MissingDay_FullBlock.xlsx':[('PeriodCoverage','G34','BLOCK'),('Payroll','X5',29),('Payroll','S5','BLOCK'),('Payroll','AB10','BLOCK'),('Payroll','I10',0)],
 'Payroll_FuturePolicy_Block.xlsx':[('Payroll','AB5','BLOCK'),('Payroll','I5',0),('Payroll','S5','BLOCK')],
 'Payroll_Contract_Change_Test.xlsx':[('ContractTerms','K5','OK'),('ContractTerms','K9','OK'),('Payroll','W5',15),('Payroll','I5',150),('Payroll','S5','BLOCK'),('Payroll','W10',15),('Payroll','I10',165),('Payroll','S10','NOT APPROVED')],
 'V8_Payment_Test.xlsx':[('Payments','L6','صالح'),('Payments','M6','دفع راتب زائد مؤكد - راجع التحويل'),('Payments','M3604','مرجع TXN مكرر'),('Payroll','M5',101),('Dashboard','B5',30),('Dashboard','B6',7.2),('ProductProfit','F5',22.8)],
 'Payroll_Full_Capacity_STRESS.xlsx':[('V31Events','J5','OK'),('V31Events','J10005','OK'),('V31Events','J20004','OK'),('Payroll','S5','BLOCK'),('Payroll','S604','BLOCK'),('Payroll','S1204','BLOCK')]
}
result={name:check(name,items) for name,items in cases.items()}
result['total_assertions']=sum(x['checks'] for x in result.values())
print(json.dumps(result,ensure_ascii=False,indent=2))
(Path(__file__).parent/'candidate'/'QA_RESULTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
