"""Synthetic worst-case populated capacity benchmark; never use as operational input."""
from datetime import datetime,timedelta
from pathlib import Path
from time import perf_counter
import openpyxl

root=Path(__file__).parent
t=perf_counter();w=openpyxl.load_workbook(root/'candidate/test/Payroll_Master.xlsx')
ev=w['V31Events'];es=ev['J30'].value
for r in range(5,20005):
    ev[f'A{r}']=f'CAP-E-{r-4:05d}'
    ev[f'B{r}']=r-4;ev[f'C{r}']='EMP-DEMO-001';ev[f'D{r}']='IN' if r%2 else 'OUT'
    ev[f'H{r}']=1795469849350+(r-5)*1000;ev[f'I{r}']='CAPACITY-TEST'
    # The actual importer writes a uniqueness check per received event.
    ev[f'J{r}']=f'=IF(AND(COUNTIF($A$5:$A$20004,A{r})=1,COUNTIF($B$5:$B$20004,B{r})=1),"OK","BLOCK")'
se=w['V31Sessions']
for r in range(5,6205):
    se[f'A{r}']=f'CAP-S-{r-4:04d}';se[f'B{r}']='EMP-DEMO-001'
    se[f'C{r}']=datetime(2026,11,1)+timedelta(days=r-5)
dy=w['V31Daily'];cov=w['PeriodCoverage']
for r in range(5,3105):
    dt=datetime(2026,11,1)+timedelta(days=r-5)
    dy[f'A{r}']='EMP-DEMO-001';dy[f'B{r}']=dt
    cov[f'A{r}']='EMP-DEMO-001';cov[f'B{r}']=dt;cov[f'C{r}']='REST';cov[f'D{r}']='CAP-REVIEWER';cov[f'E{r}']='CAP-APPROVER';cov[f'F{r}']=f'CAP-EVIDENCE-{r}'
pr=w['Payroll']
for r in range(5,1205):
    pr[f'A{r}']=f'CAP-RUN-{r-4:04d}';pr[f'B{r}']=datetime(2026,11,1);pr[f'C{r}']=datetime(2026,11,30)
    pr[f'D{r}']='EMP-DEMO-001';pr[f'AC{r}']='TERM-DEMO-001';pr[f'R{r}']='DRAFT'
print('Populated',round(perf_counter()-t,2),flush=True)
p=root/'qa'/'Payroll_Full_Capacity_STRESS.xlsx';w.save(p)
print('Saved',round(perf_counter()-t,2),'seconds',p.stat().st_size,'bytes',flush=True)
