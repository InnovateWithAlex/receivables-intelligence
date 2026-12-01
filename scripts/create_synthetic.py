import csv
from datetime import date,timedelta
from pathlib import Path
asof=date(2026,11,30)
# Each entry: customer, days overdue, opening EUR, disputed EUR. All fictional.
rows=[('Aster Industrial',-10,100000,0),('Northline Systems',-15,120000,0),('Meridian Engineering',-5,90000,0),('Vertex Components',0,80000,0),('Horizon Equipment',-25,60000,0),('Aster Industrial',15,100000,0),('Northline Systems',22,90000,0),('Meridian Engineering',5,70000,0),('Vertex Components',30,60000,0),('Aster Industrial',45,85000,25000),('Northline Systems',60,52000,0),('Meridian Engineering',31,26000,0),('Horizon Equipment',48,67000,0),('Aster Industrial',75,50000,0),('Vertex Components',90,60000,0),('Horizon Equipment',61,40000,0),('Northline Systems',121,40000,0),('Meridian Engineering',91,25000,0),('Horizon Equipment',110,35000,15000)]
p=Path(__file__).resolve().parents[1]/'data'/'invoices.csv'
with p.open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(['invoice_id','customer','invoice_date','due_date','gross','cash_paid','credit_applied','disputed','final_cash_date'])
 for k,(name,days,opening,dispute) in enumerate(rows,1):
  due=asof-timedelta(days=days); paid=10000 if k in [6,10] else 0;credit=5000 if k in [7,14] else 0
  w.writerow([f'INV-{k:03}',name,due-timedelta(days=30),due,opening+paid+credit,paid,credit,dispute,''])
 for j,(name,lates) in enumerate([('Aster Industrial',[18,24,30]),('Northline Systems',[8,13,20]),('Meridian Engineering',[-4,0,7]),('Vertex Components',[5,16]),('Horizon Equipment',[])],1):
  for k,late in enumerate(lates,1):
   due=asof-timedelta(days=180+k*35); w.writerow([f'HIST-{j}-{k}',name,due-timedelta(days=30),due,20000,20000,0,0,due+timedelta(days=late)])
