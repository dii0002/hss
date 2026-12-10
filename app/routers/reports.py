from datetime import date
from fastapi import APIRouter,Depends,Query,Response
from sqlmodel import Session
from ..database.db import get_session,transaction
from ..security import manager,require
from ..services.reports import report,csv_report,excel_report,integration_1c_csv
from ..services.salon import find,log
from .. import schemas as p
from .common import emit
router=APIRouter(prefix='/api/reports',tags=['Қаржылық есептер'])

def data(start,end,session):
    with transaction(session) as s:return report(s,start,end)

@router.get('')
def summary(start:date|None=Query(None,alias='from'),end:date|None=Query(None,alias='to'),session:Session=Depends(get_session),u=Depends(manager)):return emit(data(start,end,session))
@router.get('/export')
def csv(start:date|None=Query(None,alias='from'),end:date|None=Query(None,alias='to'),session:Session=Depends(get_session),u=Depends(manager)):
    return Response(csv_report(data(start,end,session)),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="SAN-report.csv"'})
@router.get('/excel')
def excel(start:date|None=Query(None,alias='from'),end:date|None=Query(None,alias='to'),session:Session=Depends(get_session),u=Depends(manager)):
    return Response(excel_report(data(start,end,session)),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="SAN-report.xlsx"'})

@router.get('/expenses')
def expenses(start:date|None=Query(None,alias='from'),end:date|None=Query(None,alias='to'),session:Session=Depends(get_session),u=Depends(manager)):
    start=start or date.today().replace(day=1);end=end or date.today()
    with transaction(session) as s:
        rows=[x for x in s['expenses'] if x.isActive and start<=x.expenseDate<=end]
        return emit([dict(id=x.id,category=x.category,description=x.description,amount=x.amount,expenseDate=x.expenseDate) for x in sorted(rows,key=lambda x:(x.expenseDate,x.id),reverse=True)])

@router.post('/expenses',status_code=201)
def expense_create(r:p.ExpenseInput,session:Session=Depends(get_session),u=Depends(manager)):
    require(r.expenseDate<=date.today(),'Шығын күні болашақта болмауы керек.')
    with transaction(session,True) as s:
        row=s.add('expenses',**r.model_dump(),createdByUserId=u.id)
        log(s,find(s,'users',u.id),'Create','Expense',row.id)
        ident=row.id
    return emit({'id':ident},201)

@router.delete('/expenses/{ident}')
def expense_archive(ident:int,session:Session=Depends(get_session),u=Depends(manager)):
    with transaction(session,True) as s:
        row=next((x for x in s['expenses'] if x.id==ident and x.isActive),None)
        require(row is not None,'Шығын жазбасы табылмады.',404)
        row.isActive=False
        log(s,find(s,'users',u.id),'Archive','Expense',ident)
    return emit({'id':ident,'archived':True})

@router.get('/1c.csv')
def one_c_exchange(start:date|None=Query(None,alias='from'),end:date|None=Query(None,alias='to'),session:Session=Depends(get_session),u=Depends(manager)):
    start=start or date.today().replace(day=1);end=end or date.today()
    with transaction(session) as s:
        require(start<=end and (end-start).days<=366,'Кезең 1 жылдан аспауы керек.')
        payload=integration_1c_csv(s,start,end)
    return Response(payload,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="salon-1c-exchange.csv"'})
