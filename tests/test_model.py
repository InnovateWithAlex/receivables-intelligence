from datetime import timedelta
from decimal import Decimal as D
from itertools import product
from copy import deepcopy
import csv,io
import pytest
from app.model import *
from fastapi.testclient import TestClient
from app.main import app

def invoice(**changes):
    v=dict(invoice_id='INV-A',customer='Customer A',invoice_date=AS_OF-timedelta(days=200),due_date=AS_OF-timedelta(days=20),gross='1000',cash_paid='100',credit_applied='100',disputed='200')
    return Invoice(**(v|changes))

def test_baseline():
    r=calculate(Scenario(invoices=baseline()))
    assert [r[k] for k in ('opening','overdue','severe','eligible','disputed_overdue','recovery','remaining','dso_reduction')]==list(map(D,['1250000','800000','250000','760000','40000','330250','919750','10.05']))
    assert [c['opening'] for c in r['cohorts']]==list(map(D,[450000,320000,230000,150000,100000]))
    assert [c['eligible'] for c in r['cohorts']]==list(map(D,[0,320000,205000,150000,85000]))
    assert sum(i.cash_paid for i in baseline() if i.open)>0
    assert sum(i.credit_applied for i in baseline() if i.open)==10000

@pytest.mark.parametrize('days,bucket',[(-1,0),(0,0),(1,1),(30,1),(31,2),(60,2),(61,3),(90,3),(91,4),(120,4),(121,4)])
def test_boundaries(days,bucket):
    i=invoice(due_date=AS_OF-timedelta(days=days));assert i.bucket==bucket
    assert i.eligible==(D(600) if days>0 else 0)

@pytest.mark.parametrize('rates',list(product([0,50,100],repeat=4)))
def test_independent_integer_cohort_reconciliation(rates):
    s=Scenario(invoices=baseline(),rates=rates);r=calculate(s)
    expected=sum(e*p//100 for e,p in zip([320000,205000,150000,85000],rates))
    assert r['recovery']==expected
    assert r['remaining']==1250000-expected
    assert sum(c['opening'] for c in r['customers'])==r['opening']
    assert sum(c['overdue'] for c in r['customers'])==r['overdue']
    assert sum(c['eligible'] for c in r['customers'])==r['eligible']
    assert sum(c['recovery'] for c in r['customers'])==expected
    assert sum(c['recovery'] for c in r['cohorts'])==expected
    for c in r['customers']:
        assert sum(i['opening'] for i in c['invoices'])==c['opening']
        assert sum(i['recovery'] for i in c['invoices'])==c['recovery']
        assert all(0<=i['recovery']<=i['eligible']<=i['opening'] for i in c['invoices'])
    assert all(c['remaining']>=c['disputed'] for c in r['cohorts'])

@pytest.mark.parametrize('changes',[{'gross':'-1'},{'gross':'NaN'},{'gross':'Infinity'},{'gross':'100.001'},{'cash_paid':'901'},{'credit_applied':'901'},{'disputed':'801'},{'invoice_date':AS_OF+timedelta(days=1)},{'due_date':AS_OF-timedelta(days=201)},{'final_cash_date':AS_OF},{'customer':'=SUM(1)'},{'customer':' @X'},{'customer':'x\ty'},{'invoice_id':''}])
def test_invalid_invoice(changes):
    with pytest.raises(ValueError):invoice(**changes)

@pytest.mark.parametrize('rates',[[101,0,0,0],[-1,0,0,0],[1,2,3],[1,2,3,4,5],['0.001',0,0,0],['NaN',0,0,0]])
def test_invalid_rates(rates):
    with pytest.raises(ValueError):Scenario(invoices=[invoice()],rates=rates)

def test_partial_cash_credit_dispute():
    i=invoice();r=calculate(Scenario(invoices=[i],rates=[100]*4));assert i.open==800;assert r['recovery']==600;assert r['remaining']==200
    assert r['customers'][0]['invoices'][0]['credit']==100

def test_duplicate_id():
    with pytest.raises(ValueError):Scenario(invoices=[invoice(),invoice(invoice_id='inv-a')])

def test_zero_balances_and_sales():
    r=calculate(Scenario(invoices=[invoice(gross=0,cash_paid=0,credit_applied=0,disputed=0)],annual_sales=0));assert r['opening']==r['recovery']==0;assert r['dso'] is None;assert r['dso_reduction'] is None;assert r['customers']==[]
    r=calculate(Scenario(invoices=[invoice()],annual_sales=0));assert r['dso_after'] is None

def test_history():
    r=calculate(Scenario(invoices=baseline()));rows={c['customer']:c for c in r['customers']};assert rows['Aster Industrial']['median_late']==24;assert rows['Meridian Engineering']['median_late']==0;assert rows['Vertex Components']['history_count']==2;assert rows['Vertex Components']['median_late'] is None;assert rows['Horizon Equipment']['history_count']==0;assert rows['Horizon Equipment']['behaviour']==50
    assert rows['Aster Industrial']['score']==money(D('.5')*rows['Aster Industrial']['materiality']+D('.35')*rows['Aster Industrial']['urgency']+D('.15')*rows['Aster Industrial']['behaviour'])

def test_override_fifo_and_repeated():
    s=Scenario(invoices=baseline());old=calculate(s);s.actions={'Horizon Equipment':Action(priority=1,recovery=30000,status='Committed')};r=calculate(s);assert r['customers'][0]['customer']=='Horizon Equipment';assert r['customers'][0]['recovery']==30000;assert r['customers'][0]['invoices'][0]['recovery']==20000;assert r['customers'][0]['invoices'][1]['recovery']==10000;assert r==calculate(s);s.actions={};assert calculate(s)==old

def test_override_exceeds():
    with pytest.raises(ValueError):calculate(Scenario(invoices=[invoice()],actions={'Customer A':Action(recovery=601)}))

def test_ties():
    s=Scenario(invoices=[invoice(customer='B'),invoice(invoice_id='INV-2',customer='A')]);assert [r['customer'] for r in calculate(s)['customers']]==['A','B']

def test_status_does_not_post_cash():
    s=Scenario(invoices=[invoice()]);a=calculate(s);s.actions={'Customer A':Action(status='Complete')};assert calculate(s)['recovery']==a['recovery']

def test_rounding_cent():
    r=calculate(Scenario(invoices=[invoice(gross='0.01',cash_paid=0,credit_applied=0,disputed=0)],rates=[50]*4));assert r['recovery']==D('.01')

@pytest.mark.parametrize('raw',[b'',b'bad,header\n1,2',b'\xff',(','.join(FIELDS)+'\n1,2').encode(),(','.join(FIELDS)+'\n1,2,3,4,5,6,7,8,9,10').encode()])
def test_bad_csv(raw):
    with pytest.raises(ValueError):read_csv(raw)

def test_csv_roundtrip():
    raw=(Path(__file__).resolve().parents[1]/'data'/'invoices.csv').read_bytes();assert read_csv(raw)==baseline();r=calculate(Scenario(invoices=baseline()));rows=list(csv.DictReader(io.StringIO(csv_export(r))));assert len(rows)==5;assert sum(D(x['recovery']) for x in rows)==r['recovery']

def test_export_formula_defence():
    r=calculate(Scenario(invoices=[invoice()]));r['customers'][0]['action']['action']='=1+1';assert list(csv.DictReader(io.StringIO(csv_export(r))))[0]['action']=="'=1+1"

def test_api():
    c=TestClient(app);s=c.get('/api/baseline').json();r=c.post('/api/scenario',json=s);assert r.status_code==200;assert D(str(r.json()['recovery']))==330250;assert c.post('/api/export',json=s).status_code==200;assert c.post('/api/import',content=c.get('/api/sample').content).status_code==200;assert c.post('/api/import',content=b'x').status_code==422;assert c.post('/api/import',content=b'x'*2000001).status_code==413;assert c.get('/',headers={'Origin':'https://example.org'}).status_code==403;assert c.get('/').headers['Cache-Control']=='no-store'

@pytest.mark.parametrize('prefix',['=','+','-','@','＝','＋','－','＠'])
def test_formula_prefix(prefix):
    with pytest.raises(ValueError):invoice(customer=prefix+'X')

def test_malformed_quoted_csv_api():
    r=TestClient(app).post('/api/import',content=(','.join(FIELDS)+'\n"unterminated').encode());assert r.status_code==422
