from pathlib import Path
import csv
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import Response, FileResponse
from .model import Scenario, calculate, baseline, read_csv, csv_export
app=FastAPI(title='Receivables Intelligence',version='0.1.0',docs_url=None,redoc_url=None)
ROOT=Path(__file__).resolve().parents[1]
@app.middleware('http')
async def privacy(request,call_next):
    if request.headers.get('origin') not in (None,'http://127.0.0.1:8767','http://localhost:8767'):
        return Response('Origin not allowed',403)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    response.headers['X-Content-Type-Options']='nosniff'
    return response
@app.get('/api/sample')
def sample():return FileResponse(ROOT/'data'/'invoices.csv',filename='synthetic_invoices.csv',media_type='text/csv')
@app.get('/api/baseline')
def base():return Scenario(invoices=baseline()).model_dump(mode='json')
@app.post('/api/import')
async def load(request:Request):
    raw=bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw)>2_000_000:raise HTTPException(413,'CSV exceeds 2 MB')
    try:return Scenario(invoices=read_csv(raw)).model_dump(mode='json')
    except (ValueError,UnicodeError,csv.Error) as e:raise HTTPException(422,str(e)) from e
@app.post('/api/scenario')
def scenario(s:Scenario):
    try:return calculate(s)
    except ValueError as e:raise HTTPException(422,str(e)) from e
@app.post('/api/export')
def export(s:Scenario):
    try:return Response('\ufeff'+csv_export(calculate(s)),media_type='text/csv',headers={'Content-Disposition':'attachment; filename="collection_worklist.csv"'})
    except ValueError as e:raise HTTPException(422,str(e)) from e
app.mount('/',StaticFiles(directory=ROOT/'app'/'static',html=True),name='ui')
