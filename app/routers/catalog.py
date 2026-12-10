from datetime import date
from decimal import Decimal
from fastapi import APIRouter,Depends,Query
from sqlmodel import Session,select
from ..database.db import get_session,transaction
from ..database.models import User,SalonService,ServiceCategory,MasterService,Review,now
from ..security import actor,optional_actor,manager,require
from ..services.salon import bootstrap,slots,find,log
from .. import schemas as p
from .common import emit

router=APIRouter(prefix='/api',tags=['Каталог және деректер'])

@router.get('/public/catalog')
def public_catalog(session:Session=Depends(get_session)):
    # Read only public tables, not the entire operational database.
    categories=session.exec(select(ServiceCategory)).all();services=session.exec(select(SalonService).where(SalonService.isActive==True)).all()
    masters=session.exec(select(User).where(User.roleId==3,User.isActive==True)).all();links=session.exec(select(MasterService)).all()
    reviews=session.exec(select(Review,User.fullName).join(User,User.id==Review.clientId).order_by(Review.createdAt.desc()).limit(12)).all()
    return emit(dict(serverTime=now(),features={'emailRecovery':False},categories=categories,services=services,
        masters=[dict(id=x.id,fullName=x.fullName,specialty=x.specialty,serviceIds=[m.serviceId for m in links if m.masterId==x.id]) for x in masters],
        reviews=[dict(id=r.id,rating=r.rating,reviewText=r.reviewText,createdAt=r.createdAt,name=n.split()[0]) for r,n in reviews]))

@router.get('/public/slots')
def public_slots(date:date,serviceIds:str=Query(max_length=100),masterId:int=0,appointmentId:int|None=None,session:Session=Depends(get_session),u=Depends(optional_actor)):
    try:ids=[int(x) for x in serviceIds.split(',')]
    except ValueError:require(False,'Қызмет нөмірлері дұрыс емес.')
    with transaction(session) as s:return emit(slots(s,date,ids,masterId,u,appointmentId))

@router.get('/bootstrap')
def bootstrap_data(session:Session=Depends(get_session),u=Depends(actor)):
    with transaction(session) as s:return emit(bootstrap(s,u))

@router.get('/services')
def services(search:str=Query(default='',max_length=200),min_price:Decimal|None=Query(default=None,ge=0),max_price:Decimal|None=Query(default=None,ge=0),category_id:int|None=None,session:Session=Depends(get_session)):
    require(min_price is None or max_price is None or min_price<=max_price,'Баға аралығын тексеріңіз.')
    query=select(SalonService)
    if search:query=query.where(SalonService.name.contains(search,autoescape=True))
    if min_price is not None:query=query.where(SalonService.basePrice>=min_price)
    if max_price is not None:query=query.where(SalonService.basePrice<=max_price)
    if category_id is not None:query=query.where(SalonService.categoryId==category_id)
    return emit(session.exec(query.order_by(SalonService.id)).all())

@router.get('/services/{ident}')
def service(ident:int,session:Session=Depends(get_session)):
    row=session.get(SalonService,ident);require(row is not None,'Қызмет табылмады.',404);return emit(row)

def save_service(r,ident,session,u):
    uid=u.id
    with transaction(session,True) as s:
        u=find(s,'users',uid);find(s,'service_categories',r.categoryId)
        code=r.serviceCode.upper();require(not any(x.id!=ident and x.serviceCode==code for x in s['services']),'Қызмет коды қолданылған.',409)
        values=r.model_dump();values['serviceCode']=code
        if ident:
            row=find(s,'services',ident)
            for k,v in values.items():setattr(row,k,v)
        else:row=s.add('services',**values)
        log(s,u,'Save','Service',row.id);result=row.model_dump()
    return emit(result,200 if ident else 201)

@router.post('/services',status_code=201)
def create_service(r:p.ServiceInput,session:Session=Depends(get_session),u=Depends(manager)):return save_service(r,0,session,u)

@router.put('/services/{ident}')
def update_service(ident:int,r:p.ServiceInput,session:Session=Depends(get_session),u=Depends(manager)):return save_service(r,ident,session,u)

@router.patch('/services/{ident}')
def patch_service(ident:int,r:p.ServicePatch,session:Session=Depends(get_session),u=Depends(manager)):
    uid=u.id;values=r.model_dump(exclude_unset=True);require(values and all(v is not None for v in values.values()),'Өзгертілетін өрістер бос болмауы керек.')
    with transaction(session,True) as s:
        row=find(s,'services',ident)
        for k,v in values.items():setattr(row,k,v)
        log(s,find(s,'users',uid),'Update','Service',ident);result=row.model_dump()
    return emit(result)

@router.delete('/services/{ident}',status_code=204)
def delete_service(ident:int,session:Session=Depends(get_session),u=Depends(manager)):
    from fastapi import Response
    uid=u.id
    with transaction(session,True) as s:
        row=find(s,'services',ident)
        require(not any(x.serviceId==ident for table in ['appointment_services','order_items'] for x in s[table]),'Қызмет тарихта бар. Оны мұрағаттаңыз.',409)
        for link in list(s['master_services']):
            if link.serviceId==ident:s.remove('master_services',link)
        s.remove('services',row);log(s,find(s,'users',uid),'Delete','Service',ident)
    return Response(status_code=204)
