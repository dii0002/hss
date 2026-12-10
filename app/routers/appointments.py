from fastapi import APIRouter,Depends
from sqlmodel import Session
from ..database.db import get_session,transaction
from ..security import actor,manager,require
from ..services import salon as b
from .. import schemas as p
from .common import emit

router=APIRouter(prefix='/api',tags=['Қабылдау және төлем'])

def perform(session,u,func,*args,status=200):
    uid=u.id
    with transaction(session,True) as s:result=func(s,b.find(s,'users',uid),*args)
    return emit(result,status)

@router.post('/appointments',status_code=201)
def create(r:p.Booking,session:Session=Depends(get_session),u=Depends(actor)):return perform(session,u,b.book,r,status=201)
@router.put('/appointments/{ident}')
def update(ident:int,r:p.Booking,session:Session=Depends(get_session),u=Depends(actor)):return perform(session,u,b.reschedule,ident,r)
@router.put('/appointments/{ident}/status')
def status(ident:int,r:p.Status,session:Session=Depends(get_session),u=Depends(actor)):return perform(session,u,b.change_status,ident,r)
@router.post('/orders/{ident}/payments',status_code=201)
def pay(ident:int,r:p.Pay,session:Session=Depends(get_session),u=Depends(manager)):return perform(session,u,b.pay,ident,r,status=201)

@router.post('/availability')
def availability(r:p.Booking,session:Session=Depends(get_session),u=Depends(actor)):
    with transaction(session) as s:
        _,_,services,end=b.check_booking(s,u,r)
        return emit({'available':True,'endsAt':end,'price':sum(x.basePrice for x in services)})

@router.put('/orders/{ident}/price')
def price(ident:int,r:p.Price,session:Session=Depends(get_session),u=Depends(manager)):
    uid=u.id
    with transaction(session,True) as s:
        o=b.find(s,'orders',ident)
        require(o.currentStatus not in ('Paid','Closed','Cancelled','NoShow') and not any(x.orderId==ident for x in s['payments']),'Баға төлемге дейін ғана өзгертіледі.')
        o.materialsPrice=r.materialsPrice;o.discountPercent=r.discountPercent;b.reprice(o)
        b.log(s,b.find(s,'users',uid),'Price','Order',ident);result={'id':ident,'finalPrice':o.finalPrice}
    return emit(result)

@router.post('/orders/{ident}/close-free')
def close_free(ident:int,session:Session=Depends(get_session),u=Depends(manager)):
    uid=u.id
    with transaction(session,True) as s:
        o=b.find(s,'orders',ident);require(o.currentStatus=='Completed' and o.finalPrice==0,'Тек аяқталған тегін қызмет жабылады.')
        o.currentStatus='Closed';a=b.find(s,'appointments',o.appointmentId);a.status='Closed';a.version+=1
        b.history(s,b.find(s,'users',uid),o,'Тегін қызмет жабылды')
    return emit({'id':ident})

@router.post('/reviews',status_code=201)
def review(r:p.ReviewInput,session:Session=Depends(get_session),u=Depends(actor)):
    require(u.roleId==4,'Пікірді клиент қалдырады.',403);uid=u.id
    with transaction(session,True) as s:
        o=b.find(s,'orders',r.orderId);require(o.clientId==uid,'Тапсырыс басқа клиентке тиесілі.',403)
        require(o.currentStatus in ('Paid','Closed'),'Пікір төлемнен кейін қолжетімді.')
        require(not any(x.orderId==o.id for x in s['reviews']),'Пікір қалдырылған.',409)
        row=s.add('reviews',clientId=uid,**r.model_dump());result={'id':row.id}
    return emit(result,201)
