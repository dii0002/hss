import re,secrets
from fastapi import APIRouter,Depends
from sqlmodel import Session
from ..database.db import get_session,transaction
from ..security import actor,manager,admin,require,phone,hash_password,password_rule
from ..services.salon import find,log,ACTIVE
from .. import schemas as p
from .common import emit

router=APIRouter(prefix='/api',tags=['Клиенттер және қызметкерлер'])

def edit_user(r,ident,session,u,client_only):
    uid=u.id
    require(client_only or u.roleId==1,'Қызметкерлерді тек әкімші басқарады.',403)
    with transaction(session,True) as s:
        u=find(s,'users',uid);role=4 if client_only else r.roleId
        previous=find(s,'users',ident) if ident else None
        require(not previous or previous.roleId==role,'Бар аккаунттың рөлі өзгертілмейді.')
        number=phone(r.phoneNumber);email=r.email.lower();login=r.login.lower() or (previous.login if previous else 'c'+number[1:])
        require(re.fullmatch(r'[a-z0-9._+\-]{3,80}',login),'Логин 3–80 латын әрпі немесе сан болсын.')
        require(not email or re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email),'Пошта дұрыс емес.')
        require(not any(x.id!=ident and (x.phoneNumber==number or x.login==login or (email and x.email.lower()==email)) for x in s['users']),'Телефон, пошта немесе логин тіркелген.',409)
        if not r.isActive:
            require(ident!=uid,'Өз аккаунтыңызды өшіруге болмайды.')
            require(not any(x.status in ACTIVE and (x.clientId==ident or x.masterId==ident) for x in s['appointments']),'Алдымен белсенді жазбаларды аяқтаңыз.')
            if role==1:require(any(x.id!=ident and x.roleId==1 and x.isActive for x in s['users']),'Белсенді әкімші қалуы керек.')
        values=r.model_dump(exclude={'password'});values.update(roleId=role,login=login,phoneNumber=number,email=email)
        values['color']=r.color if re.fullmatch(r'#[0-9a-fA-F]{6}',r.color) else '#88715b'
        if r.password:
            require(u.roleId==1,'Құпиясөзді әкімші белгілейді.',403);password_rule(r.password);values['passwordHash']=hash_password(r.password)
        if previous:
            for k,v in values.items():setattr(previous,k,v)
            row=previous
        else:
            values.setdefault('passwordHash',hash_password(secrets.token_urlsafe(18)))
            row=s.add('users',**values)
            if role==4:s.add('client_bonuses',clientId=row.id)
        log(s,u,'Save','User',row.id);result={'id':row.id}
    return emit(result,200 if ident else 201)

@router.post('/clients',status_code=201)
def client_create(r:p.UserEdit,session:Session=Depends(get_session),u=Depends(manager)):return edit_user(r,0,session,u,True)
@router.put('/clients/{ident}')
def client_update(ident:int,r:p.UserEdit,session:Session=Depends(get_session),u=Depends(manager)):return edit_user(r,ident,session,u,True)
@router.post('/users',status_code=201)
def user_create(r:p.UserEdit,session:Session=Depends(get_session),u=Depends(admin)):return edit_user(r,0,session,u,False)
@router.put('/users/{ident}')
def user_update(ident:int,r:p.UserEdit,session:Session=Depends(get_session),u=Depends(admin)):return edit_user(r,ident,session,u,False)

def name_edit(table,r,ident,session,u):
    uid=u.id
    with transaction(session,True) as s:
        require(not any(x.id!=ident and x.name==r.name for x in s[table]),'Бұл атау бар.',409)
        if table=='workplaces' and not r.isActive:require(not any(a.workplaceId==ident and a.status in ACTIVE for a in s['appointments']),'Бұл орынға белсенді жазбалар бар.')
        values={'name':r.name,**({'isActive':r.isActive} if table=='workplaces' else {'description':r.description})}
        if ident:
            row=find(s,table,ident)
            for k,v in values.items():setattr(row,k,v)
        else:row=s.add(table,**values)
        log(s,find(s,'users',uid),'Save',table,row.id);result={'id':row.id}
    return emit(result,200 if ident else 201)

@router.post('/workplaces',status_code=201)
def place_create(r:p.NameInput,session:Session=Depends(get_session),u=Depends(manager)):return name_edit('workplaces',r,0,session,u)
@router.put('/workplaces/{ident}')
def place_update(ident:int,r:p.NameInput,session:Session=Depends(get_session),u=Depends(manager)):return name_edit('workplaces',r,ident,session,u)
@router.post('/categories',status_code=201)
def category_create(r:p.NameInput,session:Session=Depends(get_session),u=Depends(manager)):return name_edit('service_categories',r,0,session,u)
@router.put('/categories/{ident}')
def category_update(ident:int,r:p.NameInput,session:Session=Depends(get_session),u=Depends(manager)):return name_edit('service_categories',r,ident,session,u)

@router.put('/clients/{ident}/bonus')
def bonus(ident:int,r:p.Bonus,session:Session=Depends(get_session),u=Depends(manager)):
    uid=u.id
    with transaction(session,True) as s:
        b=next((b for b in s['client_bonuses'] if b.clientId==ident),None);require(b is not None,'Клиент табылмады.',404)
        b.bonusPoints=r.bonusPoints;b.personalDiscountPercent=r.personalDiscountPercent
        log(s,find(s,'users',uid),'Bonus','User',ident)
    return emit({'id':ident})

@router.put('/masters/{ident}/settings')
def settings(ident:int,r:p.Settings,session:Session=Depends(get_session),u=Depends(manager)):
    uid=u.id
    with transaction(session,True) as s:
        require(find(s,'users',ident).roleId==3,'Шеберді таңдаңыз.')
        require(len(r.serviceIds)==len(set(r.serviceIds)) and all(any(x.id==i for x in s['services']) for i in r.serviceIds),'Қызметтерді тексеріңіз.')
        require(len(r.schedule)==len({x.dayOfWeek for x in r.schedule}) and all(x.startMinute<x.endMinute for x in r.schedule),'Кестені тексеріңіз.')
        for a in s['appointments']:
            if a.masterId!=ident or a.status not in ACTIVE:continue
            shift=next((x for x in r.schedule if x.dayOfWeek==(a.startsAt.weekday()+1)%7),None)
            require(shift and a.startsAt.hour*60+a.startsAt.minute>=shift.startMinute and a.endsAt.hour*60+a.endsAt.minute<=shift.endMinute and all(x.serviceId in r.serviceIds for x in s['appointment_services'] if x.appointmentId==a.id),'Кесте бар жазбаларға қайшы.')
        for table in ('master_services','master_schedules'):
            for x in list(s[table]):
                if x.masterId==ident:s.remove(table,x)
        for sid in r.serviceIds:s.add('master_services',masterId=ident,serviceId=sid)
        for shift in r.schedule:s.add('master_schedules',masterId=ident,**shift.model_dump())
        log(s,find(s,'users',uid),'Schedule','User',ident)
    return emit({'id':ident})
