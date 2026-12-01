from datetime import date, timedelta
from decimal import Decimal as D, ROUND_HALF_UP
from collections import defaultdict
from statistics import median
import csv, io, re
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
AS_OF=date(2026,11,30); END=AS_OF+timedelta(days=30)
BUCKETS=['Current','1–30','31–60','61–90','91+']; CENT=D('.01'); ZERO=D(0)
FIELDS=['invoice_id','customer','invoice_date','due_date','gross','cash_paid','credit_applied','disputed','final_cash_date']
DEFAULT_RATES=[60,45,25,10]
def money(x): return D(x).quantize(CENT,rounding=ROUND_HALF_UP)
def safe_text(s):
    if not s or len(s)>100 or s!=s.strip() or s[0] in '=+-@＝＋－＠' or any(ord(c)<32 or ord(c)==127 for c in s): raise ValueError('Unsafe or empty text')
    return s
class Invoice(BaseModel):
    model_config=ConfigDict(extra='forbid')
    invoice_id:str; customer:str; invoice_date:date; due_date:date
    gross:D=Field(ge=0,le=100000000,decimal_places=2); cash_paid:D=Field(ge=0,le=100000000,decimal_places=2); credit_applied:D=Field(ge=0,le=100000000,decimal_places=2); disputed:D=Field(ge=0,le=100000000,decimal_places=2); final_cash_date:date|None=None
    @field_validator('invoice_id','customer')
    @classmethod
    def text(cls,v): return safe_text(v)
    @model_validator(mode='after')
    def check(self):
        if self.invoice_date>AS_OF or self.due_date<self.invoice_date: raise ValueError('Invalid invoice or due date')
        if self.cash_paid+self.credit_applied>self.gross or self.disputed>self.open: raise ValueError('Payments, credits or dispute exceed balance')
        if self.final_cash_date and (not self.invoice_date<=self.final_cash_date<=AS_OF or self.open!=0 or self.credit_applied!=0 or self.gross==0): raise ValueError('Final cash date requires fully cash-settled positive invoice without credits, as of reporting date')
        return self
    @property
    def open(self): return money(self.gross-self.cash_paid-self.credit_applied)
    @property
    def days(self): return (AS_OF-self.due_date).days
    @property
    def bucket(self): return 0 if self.days<=0 else 1 if self.days<=30 else 2 if self.days<=60 else 3 if self.days<=90 else 4
    @property
    def eligible(self): return self.open-self.disputed if self.days>0 else ZERO
class Action(BaseModel):
    model_config=ConfigDict(extra='forbid')
    owner:str='Credit control'; action:str='Request payment commitment'; target:date=AS_OF+timedelta(days=7); status:str='Planned'; priority:int|None=Field(default=None,ge=1,le=500); recovery:D|None=Field(default=None,ge=0,le=100000000,decimal_places=2)
    @field_validator('owner','action')
    @classmethod
    def text(cls,v): return safe_text(v)
    @model_validator(mode='after')
    def check(self):
        if self.status not in ['Planned','In progress','Committed','Blocked','Complete']: raise ValueError('Invalid status')
        if not AS_OF<=self.target<=END: raise ValueError('Target outside scenario window')
        return self
class Scenario(BaseModel):
    model_config=ConfigDict(extra='forbid')
    invoices:list[Invoice]=Field(min_length=1,max_length=2000)
    rates:list[D]=Field(default_factory=lambda:list(map(D,DEFAULT_RATES)),min_length=4,max_length=4)
    annual_sales:D=Field(default=D(12000000),ge=0,le=100000000000,decimal_places=2)
    actions:dict[str,Action]=Field(default_factory=dict)
    @model_validator(mode='after')
    def check(self):
        ids=[i.invoice_id.casefold() for i in self.invoices]
        if len(set(ids))!=len(ids): raise ValueError('Duplicate invoice identifier (case-insensitive)')
        if any(not x.is_finite() or not 0<=x<=100 or x!=x.quantize(CENT) for x in self.rates): raise ValueError('Rates must be 0–100%, at most two decimals')
        if set(self.actions)-{i.customer for i in self.invoices if i.open>0}: raise ValueError('Unknown action customer')
        return self

def read_csv(raw):
    if len(raw)>2_000_000: raise ValueError('File exceeds 2 MB')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    if reader.fieldnames!=FIELDS: raise ValueError('CSV headers must match template exactly')
    rows=[]
    for line,row in enumerate(reader,2):
        if len(rows)>=2000: raise ValueError('Maximum 2000 invoices')
        if None in row or any(v is None for v in row.values()): raise ValueError(f'Row {line}: wrong number of fields')
        row['final_cash_date']=row['final_cash_date'] or None
        try: rows.append(Invoice(**row))
        except ValueError as e: raise ValueError(f'Row {line}: {e}') from e
    return Scenario(invoices=rows).invoices

def baseline(): return read_csv((Path(__file__).resolve().parents[1]/'data'/'invoices.csv').read_bytes())
def calculate(s):
    groups=defaultdict(list); history=defaultdict(list)
    for i in s.invoices:
        if i.open>0: groups[i.customer].append(i)
        if i.final_cash_date: history[i.customer].append((i.final_cash_date-i.due_date).days)
    rows=[]; cohort=[dict(label=b,opening=ZERO,eligible=ZERO,disputed=ZERO,recovery=ZERO) for b in BUCKETS]
    maximum=max((sum(i.eligible for i in g) for g in groups.values()),default=ZERO)
    for customer,g in groups.items():
        g=sorted(g,key=lambda i:(i.due_date,i.invoice_id)); eligible=sum((i.eligible for i in g),ZERO); overdue=sum((i.open for i in g if i.days>0),ZERO); disputed=sum((i.disputed for i in g if i.days>0),ZERO)
        n=len(history[customer]); late=D(str(median(history[customer]))) if n>=3 else None
        material=eligible/maximum if maximum else ZERO
        severity=sum((i.eligible*D(min(max(i.days,0),120))/120 for i in g),ZERO)/eligible if eligible else ZERO
        behaviour=min(max(late,ZERO),D(60))/60 if late is not None else D('.5')
        score=money(100*(D('.50')*material+D('.35')*severity+D('.15')*behaviour)) if eligible else ZERO
        action=s.actions.get(customer,Action(owner='Credit control' if eligible else 'Finance / customer service',action=('Request payment commitment; route dispute' if disputed else 'Request payment commitment') if eligible else 'Resolve dispute' if disputed else 'Monitor due dates'))
        if action.recovery is not None and action.recovery>eligible: raise ValueError(f'{customer}: recovery exceeds eligible balance')
        left=action.recovery; inv=[]
        for i in g:
            receipt=money(i.eligible*s.rates[i.bucket-1]/100) if i.bucket else ZERO
            if left is not None: receipt=min(i.eligible,left); left-=receipt
            c=cohort[i.bucket]; c['opening']+=i.open; c['eligible']+=i.eligible; c['disputed']+=i.disputed; c['recovery']+=receipt
            inv.append(dict(invoice_id=i.invoice_id,due_date=i.due_date.isoformat(),days=i.days,bucket=BUCKETS[i.bucket],gross=i.gross,cash_paid=i.cash_paid,credit=i.credit_applied,opening=i.open,disputed=i.disputed,eligible=i.eligible,recovery=receipt))
        rows.append(dict(customer=customer,opening=sum((i.open for i in g),ZERO),overdue=overdue,eligible=eligible,disputed=disputed,history_count=n,median_late=late,materiality=money(material*100),urgency=money(severity*100),behaviour=money(behaviour*100),score=score,action=action.model_dump(mode='json'),recovery=sum((i['recovery'] for i in inv),ZERO),invoices=inv))
    rows.sort(key=lambda r:(r['action']['priority'] is None,r['action']['priority'] or 0,-r['score'],-r['eligible'],r['customer'].casefold(),r['customer']))
    for c in cohort:c['remaining']=c['opening']-c['recovery']
    total=sum((c['opening'] for c in cohort),ZERO); recovered=sum((c['recovery'] for c in cohort),ZERO); overdue=sum((c['opening'] for c in cohort[1:]),ZERO)
    return dict(reporting_date=AS_OF.isoformat(),horizon=END.isoformat(),opening=total,overdue=overdue,severe=cohort[3]['opening']+cohort[4]['opening'],eligible=sum((c['eligible'] for c in cohort),ZERO),disputed_overdue=sum((c['disputed'] for c in cohort[1:]),ZERO),recovery=recovered,remaining=total-recovered,annual_sales=s.annual_sales,dso=money(total/s.annual_sales*365) if s.annual_sales else None,dso_after=money((total-recovered)/s.annual_sales*365) if s.annual_sales else None,dso_reduction=money(recovered/s.annual_sales*365) if s.annual_sales else None,cohorts=cohort,customers=rows)

def csv_export(result):
    out=io.StringIO(newline=''); w=csv.writer(out); w.writerow(['customer','overdue','eligible','disputed_overdue','score','materiality','age_urgency','behaviour','history_count','median_lateness','recovery','owner','action','target','status','manual_priority'])
    def safe(v):
        t=str(v if v is not None else ''); return "'"+t if t.lstrip().startswith(('=','+','-','@','＝','＋','－','＠','\t','\r','\n')) else t
    for r in result['customers']:
        a=r['action'];w.writerow([safe(v) for v in [r['customer'],r['overdue'],r['eligible'],r['disputed'],r['score'],r['materiality'],r['urgency'],r['behaviour'],r['history_count'],r['median_late'],r['recovery'],a['owner'],a['action'],a['target'],a['status'],a['priority']]])
    return out.getvalue()
