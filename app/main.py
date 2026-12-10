"""FastAPI және бастапқы SÄN интерфейсі бір origin ішінде жұмыс істейді."""
import logging,os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,Request,HTTPException,Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError,OperationalError
from sqlalchemy import text
from sqlmodel import Session
from .database.db import init_db,get_session
from .database.seed_data import seed
from .routers import auth,catalog,manage,appointments,reports

@asynccontextmanager
async def lifespan(app):
    from .profiling import start_metrics
    init_db();seed();stop_metrics=start_metrics()
    try:yield
    finally:stop_metrics()

app=FastAPI(title='SÄN шаштараз ақпараттық жүйесі',version='1.8.0',description='Клиенттер, шеберлер, қабылдау, кезек және төлемдер. Өзгерту сұрауларына X-Salon-Request: 1 қажет.',lifespan=lifespan)

@app.exception_handler(HTTPException)
async def http_error(request,exc):return JSONResponse({'error':exc.detail},status_code=exc.status_code,headers=exc.headers)
@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    invalid_json=any(x['type']=='json_invalid' for x in exc.errors())
    return JSONResponse({'error':'JSON пішімі дұрыс емес.' if invalid_json else 'Өрістердің мәндерін тексеріңіз.','fields':[str(x['loc'][-1]) for x in exc.errors()]},status_code=400 if invalid_json else 422)
@app.exception_handler(IntegrityError)
async def conflict(request,exc):return JSONResponse({'error':'Деректер байланысы немесе бірегейлік шарты бұзылды.'},status_code=409)
@app.exception_handler(OperationalError)
async def database_busy(request,exc):
    logging.getLogger('salon').warning('Database operation unavailable')
    return JSONResponse({'error':'Дерекқор бос емес. Қайта көріңіз.'},status_code=503)

@app.middleware('http')
async def boundary(request:Request,call_next):
    if request.url.path.startswith('/api') and request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin');expected=f'{request.url.scheme}://{request.url.netloc}'
        if request.headers.get('X-Salon-Request')!='1' or (origin and origin!=expected):return JSONResponse({'error':'Сұрау көзіне рұқсат жоқ.'},status_code=403)
        try:too_large=int(request.headers.get('content-length','0'))>65536
        except ValueError:too_large=True
        if too_large:return JSONResponse({'error':'Сұрау көлемі тым үлкен.'},status_code=413)
        body=await request.body()
        if len(body)>65536:return JSONResponse({'error':'Сұрау көлемі тым үлкен.'},status_code=413)
    try:response=await call_next(request)
    except Exception:
        logging.getLogger('salon').error('Request failed: %s',request.url.path)
        return JSONResponse({'error':'Әрекет орындалмады. Қайта көріңіз.'},status_code=500)
    response.headers['X-Content-Type-Options']='nosniff';response.headers['X-Frame-Options']='DENY';response.headers['Referrer-Policy']='same-origin'
    if request.url.path not in ('/docs','/redoc'):
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if request.url.path.startswith('/api'):response.headers['Cache-Control']='no-store'
    return response

@app.get('/api/health',tags=['Жүйе күйі'])
@app.get('/healthz',include_in_schema=False)
def health(session:Session=Depends(get_session)):
    session.exec(text('SELECT 1')).one();return {'status':'ok','application':'SÄN-atelier','version':'1.8.0'}

for router in (auth.router,catalog.router,manage.router,appointments.router,reports.router):app.include_router(router)
app.mount('/',StaticFiles(directory=Path(__file__).parent/'frontend/static',html=True),name='site')
