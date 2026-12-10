"""Қабылдау, кезек, төлем және каталогтың ортақ бизнес ережелері."""
from datetime import datetime, timedelta, time
from decimal import Decimal, ROUND_HALF_UP
import uuid
from ..database.models import now
from ..security import require

ACTIVE={'Booked','Waiting','InProgress'}
DONE={'Completed','Paid','Closed'}

def find(s, table, ident):
    row=next((x for x in s[table] if x.id==ident),None)
    require(row is not None,'Жазба табылмады.',404)
    return row

def log(s,u,action,entity,ident):
    return s.add('audit_logs',actorId=u.id,action=action,entity=entity,entityId=ident)

def history(s,u,o,comment):
    s.add('order_status_history',orderId=o.id,statusName=o.currentStatus,changedByUserId=u.id,comments=comment)

def visible(u,a):
    return u.roleId in (1,2) or (u.roleId==3 and a.masterId==u.id) or (u.roleId==4 and a.clientId==u.id)

def money(x): return Decimal(x).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)

def reprice(o):
    o.discountAmount=money(o.totalServicesPrice*o.discountPercent/100)
    o.finalPrice=o.totalServicesPrice+o.materialsPrice-o.discountAmount

def view_user(u, contact=True):
    d=u.model_dump(exclude={'passwordHash','sessionNonce'})
    d['emailVerified']=False
    if not contact:
        for key in ('email','phoneNumber','address','login'):d[key]=''
    return d

def bootstrap(s,u):
    ap=[a for a in s['appointments'] if visible(u,a)]; aids={a.id for a in ap}
    orders=[o for o in s['orders'] if o.appointmentId in aids]; oids={o.id for o in orders}
    clients={a.clientId for a in ap}|{u.id}; managed=u.roleId in (1,2)
    return dict(me=view_user(u),serverTime=now(),storage='SQLite',roles=s['roles'],
        users=[view_user(x,managed or x.id==u.id or (u.roleId==3 and x.id in clients)) for x in s['users'] if managed or x.roleId==3 or x.id==u.id or (u.roleId==3 and x.id in clients)],
        categories=s['service_categories'],services=s['services'],workplaces=s['workplaces'],masterServices=s['master_services'],masterSchedules=s['master_schedules'],appointments=ap,
        appointmentServices=[x for x in s['appointment_services'] if x.appointmentId in aids],orders=orders,
        orderItems=[x for x in s['order_items'] if x.orderId in oids],history=[x for x in s['order_status_history'] if x.orderId in oids],
        payments=[x for x in s['payments'] if x.orderId in oids and (managed or u.roleId==4)],
        bonuses=[x for x in s['client_bonuses'] if managed or x.clientId==u.id],
        reviews=[x for x in s['reviews'] if managed or x.clientId==u.id or (u.roleId==3 and x.orderId in oids)],
        queue=[x for x in s['queue_entries'] if x.appointmentId in aids],audit=sorted(s['audit_logs'],key=lambda x:x.id,reverse=True)[:100] if u.roleId==1 else [])

def slots(s,date,ids,master_id,u=None,appointment_id=None):
    require(now().date()<=date<=now().date()+timedelta(days=90),'Алдағы 90 күн ішінен күн таңдаңыз.')
    require(1<=len(ids)<=10 and len(ids)==len(set(ids)),'1–10 түрлі қызмет таңдаңыз.')
    services=[find(s,'services',i) for i in ids]; require(all(x.isActive for x in services),'Қызмет қолжетімсіз.')
    client_id=u.id if u and u.roleId==4 else None; exclude=0
    if appointment_id:
        a=find(s,'appointments',appointment_id)
        require(u is not None and visible(u,a),'Бұл жазбаға қолжетімділік жоқ.',403)
        require(a.status in ('Booked','Waiting'),'Бұл жазбаны ауыстыруға болмайды.')
        client_id=a.clientId;exclude=a.id
    duration=sum(x.durationMinutes for x in services);result=[]
    for master in s['users']:
        if master.roleId!=3 or not master.isActive or (master_id and master.id!=master_id):continue
        offered={x.serviceId for x in s['master_services'] if x.masterId==master.id}
        if not set(ids)<=offered:continue
        shift=next((x for x in s['master_schedules'] if x.masterId==master.id and x.dayOfWeek==(date.weekday()+1)%7),None)
        if not shift:continue
        for minute in range(shift.startMinute,shift.endMinute-duration+1,30):
            start=datetime.combine(date,time())+timedelta(minutes=minute);end=start+timedelta(minutes=duration)
            if start<now()+timedelta(minutes=10):continue
            conflicts=[a for a in s['appointments'] if a.id!=exclude and a.status in ACTIVE and a.startsAt<end and a.endsAt>start]
            if any(a.masterId==master.id or a.clientId==client_id for a in conflicts):continue
            place=next((w for w in s['workplaces'] if w.isActive and not any(a.workplaceId==w.id for a in conflicts)),None)
            if place:result.append(dict(startsAt=start,endsAt=end,masterId=master.id,workplaceId=place.id))
    return dict(slots=result,durationMinutes=duration,price=sum(x.basePrice for x in services))

def check_booking(s,u,r,exclude=0):
    require(u.roleId in (1,2,4),'Шебер аккаунты жазба жасай алмайды.',403)
    client=find(s,'users',u.id if u.roleId==4 else r.clientId)
    master=find(s,'users',r.masterId);place=find(s,'workplaces',r.workplaceId)
    require(client.roleId==4 and client.isActive,'Белсенді клиентті таңдаңыз.')
    require(master.roleId==3 and master.isActive and place.isActive,'Шебер немесе орын қолжетімсіз.')
    require(len(r.serviceIds)==len(set(r.serviceIds)),'Қызмет қайталанбауы керек.')
    services=[find(s,'services',i) for i in r.serviceIds]
    require(all(x.isActive for x in services),'Қызмет қолжетімсіз.')
    offered={x.serviceId for x in s['master_services'] if x.masterId==master.id}
    require(set(r.serviceIds)<=offered,'Шебер таңдалған қызметті орындамайды.')
    end=r.startsAt+timedelta(minutes=sum(x.durationMinutes for x in services))
    require(now()-timedelta(minutes=5)<=r.startsAt<=now()+timedelta(days=365),'Алдағы бір жыл ішінен уақыт таңдаңыз.')
    shift=next((x for x in s['master_schedules'] if x.masterId==master.id and x.dayOfWeek==(r.startsAt.weekday()+1)%7),None)
    require(shift and r.startsAt.date()==end.date() and r.startsAt.hour*60+r.startsAt.minute>=shift.startMinute and end.hour*60+end.minute<=shift.endMinute,'Жазба жұмыс уақытынан тыс.')
    require(not any(a.id!=exclude and a.status in ACTIVE and a.startsAt<end and a.endsAt>r.startsAt and (a.masterId==master.id or a.workplaceId==place.id or a.clientId==client.id) for a in s['appointments']),'Бұл уақыт бос емес.',409)
    return client,master,services,end

def add_items(s,a,o,services):
    for x in services:
        s.add('appointment_services',appointmentId=a.id,serviceId=x.id,unitPrice=x.basePrice,durationMinutes=x.durationMinutes)
        s.add('order_items',orderId=o.id,serviceId=x.id,quantity=1,unitPrice=x.basePrice,totalPrice=x.basePrice)
    o.totalServicesPrice=sum(x.basePrice for x in services);reprice(o)

def book(s,u,r):
    client,master,services,end=check_booking(s,u,r)
    walk=r.source=='WalkIn'
    require(not walk or (u.roleId in (1,2) and r.startsAt.date()==now().date()),'Тікелей кезекті әкімші бүгінге қоса алады.',403)
    a=s.add('appointments',clientId=client.id,masterId=master.id,workplaceId=r.workplaceId,startsAt=r.startsAt,endsAt=end,notes=r.notes,source=r.source,status='Waiting' if walk else 'Booked')
    discount=next((b.personalDiscountPercent for b in s['client_bonuses'] if b.clientId==client.id),Decimal(0))
    oid=max((o.id for o in s['orders']),default=0)+1
    o=s.add('orders',orderNumber=f'HS-{now().year}-{oid:04}',appointmentId=a.id,clientId=client.id,masterId=master.id,workplaceId=r.workplaceId,currentStatus=a.status,notes=r.notes,discountPercent=discount)
    add_items(s,a,o,services)
    history(s,u,o,'Жазба жасалды');log(s,u,'Create','Appointment',a.id)
    if walk:s.add('queue_entries',appointmentId=a.id)
    return dict(id=a.id,orderId=o.id)

def reschedule(s,u,ident,r):
    a=find(s,'appointments',ident)
    require(visible(u,a),'Рұқсат жоқ.',403);require(a.version==r.version,'Жазба өзгертілген. Бетті жаңартыңыз.',409)
    require(a.status in ('Booked','Waiting'),'Қызмет басталғаннан кейін ауыстыруға болмайды.')
    require(u.roleId==4 or r.clientId==a.clientId,'Бар жазбаның клиентін өзгертуге болмайды.')
    r.clientId=a.clientId
    _,_,services,end=check_booking(s,u,r,ident)
    o=next(o for o in s['orders'] if o.appointmentId==a.id)
    require(not any(p.orderId==o.id for p in s['payments']),'Төленген тапсырыс ауыстырылмайды.')
    for key in ('masterId','workplaceId','startsAt','notes'):setattr(a,key,getattr(r,key))
    a.endsAt=end;a.version+=1;a.status='Booked'
    o.masterId=a.masterId;o.workplaceId=a.workplaceId;o.notes=a.notes;o.currentStatus='Booked'
    for table,key,value in [('appointment_services','appointmentId',a.id),('order_items','orderId',o.id)]:
        for row in list(s[table]):
            if getattr(row,key)==value:s.remove(table,row)
    add_items(s,a,o,services)
    for q in s['queue_entries']:
        if q.appointmentId==a.id:q.status='Cancelled'
    history(s,u,o,'Жазба ауыстырылды');log(s,u,'Reschedule','Appointment',a.id)
    return {'id':a.id}

def change_status(s,u,ident,r):
    a=find(s,'appointments',ident);require(visible(u,a),'Рұқсат жоқ.',403)
    require(a.version==r.version,'Жазба өзгертілген. Бетті жаңартыңыз.',409)
    if u.roleId==4:require(r.status=='Cancelled' and a.status=='Booked','Клиент тек жоспарланған жазбадан бас тарта алады.',403)
    if u.roleId==3:require(r.status in ('InProgress','Completed'),'Шебер қызметті бастайды немесе аяқтайды.',403)
    transitions={'Booked':['Waiting','InProgress','Cancelled','NoShow'],'Waiting':['InProgress','Cancelled'],'InProgress':['Completed'],'Paid':['Closed']}
    require(r.status in transitions.get(a.status,[]),'Бұл күйге өтуге болмайды.')
    if r.status in ('Waiting','InProgress'):require(a.startsAt.date()==now().date(),'Қызмет жазылған күні көрсетіледі.')
    if r.status=='NoShow':require(a.startsAt<now(),'Қабылдау уақыты әлі келген жоқ.')
    if r.status=='InProgress':require(not any(x.id!=a.id and x.status=='InProgress' and (x.masterId==a.masterId or x.workplaceId==a.workplaceId) for x in s['appointments']),'Шебер немесе орын әлі босамады.',409)
    a.status=r.status;a.version+=1;o=next(x for x in s['orders'] if x.appointmentId==a.id);o.currentStatus=r.status
    q=next((x for x in s['queue_entries'] if x.appointmentId==a.id),None)
    if r.status=='Waiting':
        if q is None:q=s.add('queue_entries',appointmentId=a.id)
        q.status='Waiting';q.arrivedAt=now()
    if q:
        q.status={'InProgress':'Serving','Completed':'Done','Cancelled':'Cancelled','NoShow':'Cancelled'}.get(r.status,q.status)
        if r.status=='InProgress':q.calledAt=now()
    history(s,u,o,'Күй өзгертілді');log(s,u,r.status,'Appointment',ident)
    return {'id':ident}

def pay(s,u,ident,r):
    o=find(s,'orders',ident)
    try:uuid.UUID(r.requestKey)
    except ValueError:require(False,'Төлемнің UUID кілтін енгізіңіз.')
    prior=next((p for p in s['payments'] if p.requestKey==r.requestKey),None)
    if prior:
        require(prior.orderId==ident and prior.amountPaid==r.amount and prior.paymentMethod==r.method,'Бұл кілт басқа төлемге қолданылған.',409)
        return {'id':prior.id,'duplicate':True}
    require(o.currentStatus=='Completed','Төлем қызмет аяқталғаннан кейін қабылданады.')
    remaining=o.finalPrice-sum((p.amountPaid for p in s['payments'] if p.orderId==ident),Decimal(0))
    require(r.amount<=remaining,'Төлем сомасы қалдықтан асып тұр.')
    p=s.add('payments',orderId=ident,amountPaid=r.amount,paymentMethod=r.method,receivedByUserId=u.id,requestKey=r.requestKey)
    if r.amount==remaining:
        o.currentStatus='Paid';a=find(s,'appointments',o.appointmentId);a.status='Paid';a.version+=1
        b=next(b for b in s['client_bonuses'] if b.clientId==o.clientId);b.bonusPoints+=int(o.finalPrice//100);b.lastUpdatedAt=now()
        history(s,u,o,'Тапсырыс толық төленді')
    log(s,u,'Payment','Order',ident)
    return {'id':p.id,'remaining':remaining-r.amount}
