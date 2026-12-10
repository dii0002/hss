"""Бастапқы каталог SÄN сайтынан; операциялар тек оқу мысалдары."""
import json,os,secrets,uuid
from pathlib import Path
from datetime import timedelta
from decimal import Decimal
from sqlmodel import Session, select
from .models import User, now
from .db import engine, init_db, transaction, ROOT
from ..security import hash_password
from ..services.salon import add_items,history

def seed(session=None, demo=None, password=None):
    if session is None:
        init_db()
        with Session(engine) as owned:return seed(owned,demo,password)
    if session.exec(select(User)).first():return False
    # A fresh installation starts without fictitious sales, appointments or reviews.
    demo=(os.getenv('SALON_DEMO','0')=='1') if demo is None else demo
    source=json.loads((ROOT/'data/catalog.json').read_text(encoding='utf-8'))
    owner_path=ROOT/'data/owner.json'
    owner=json.loads(owner_path.read_text(encoding='utf-8')) if owner_path.exists() and not password else {}
    initial=password or os.getenv('SALON_ADMIN_PASSWORD') or secrets.token_urlsafe(18)
    initial_hash=hash_password(initial)
    with transaction(session,True) as s:
        for name in ['Әкімші','Менеджер','Шебер','Клиент']:s.add('roles',name=name)
        for raw in source['Users'][:27 if demo else 7]:
            n=int(raw.get('Id',raw.get('UserId'))); role=1 if n==1 else 2 if n==2 else 3 if n<=7 else 4
            u=s.add('users',fullName=owner.get('fullName','Бижанқызы Дидар') if n==1 else raw['FullName'],roleId=role,
                login='admin' if n==1 else 'manager' if n==2 else f'master{n-2}' if n<=7 else f'client{n-7}',
                email=owner.get('email',os.getenv('SALON_ADMIN_EMAIL','admin@example.invalid')) if n==1 else f'oqy-{n}@example.invalid',
                phoneNumber=f'+7700000{n:04}',passwordHash=owner.get('passwordHash',initial_hash) if n==1 else initial_hash if password else hash_password(secrets.token_urlsafe(18)),
                specialty=raw.get('Specialty','Шаш шебері') if role==3 else '',color=raw.get('Color','#88715b'))
            if role==4:s.add('client_bonuses',clientId=n,personalDiscountPercent=5 if n%4==0 else 0)
            if n<=5:s.add('account_security',userId=n)
        for raw in source['ServiceCategories']:
            s.add('service_categories',name=raw.get('Name',raw.get('CategoryName','')),description=raw.get('Description',''))
        for raw in source['Services']:
            r={k[0].lower()+k[1:]:v for k,v in raw.items() if k!='Id'}
            if 'serviceName' in r:r['name']=r.pop('serviceName')
            s.add('services',**r)
        for raw in source['Workplaces']:
            s.add('workplaces',name=raw.get('Name',raw.get('WorkplaceName','')),isActive=True)
        for mid in range(3,8):
            for service in s['services']:s.add('master_services',masterId=mid,serviceId=service.id)
            for day in range(7):s.add('master_schedules',masterId=mid,dayOfWeek=day,startMinute=600,endMinute=1200)
        if demo:
            owner_user=s['users'][0]
            for i in range(24):
                client=8+i%20;master=3+i%5;service=s['services'][i%10]
                start=(now().replace(hour=10,minute=0,second=0,microsecond=0)-timedelta(days=24-i))
                a=s.add('appointments',clientId=client,masterId=master,workplaceId=master-2,startsAt=start,endsAt=start+timedelta(minutes=service.durationMinutes),status='Closed',createdAt=start-timedelta(days=1))
                discount=next(b.personalDiscountPercent for b in s['client_bonuses'] if b.clientId==client)
                o=s.add('orders',orderNumber=f'HS-{start.year}-{i+1:04}',appointmentId=a.id,clientId=client,masterId=master,workplaceId=master-2,currentStatus='Closed',discountPercent=discount,createdAt=start)
                add_items(s,a,o,[service])
                s.add('payments',orderId=o.id,amountPaid=o.finalPrice,paymentMethod=['Cash','Card','Kaspi'][i%3],paymentDate=a.endsAt,receivedByUserId=1,requestKey=str(uuid.uuid4()))
                history(s,owner_user,o,'Оқу мысалы ретінде енгізілді')
                if i<5:
                    s.add('reviews',orderId=o.id,clientId=client,rating=5,reviewText=['Қызмет ұнады.','Шебер мұқият жұмыс істеді.','Шаш үлгісі жарасты.','Қабылдау уақытында басталды.','Күтімге ризамын.'][i],createdAt=a.endsAt)
                    s.add('queue_entries',appointmentId=a.id,status='Done',arrivedAt=start,calledAt=start)
                    s.add('audit_logs',actorId=1,action='Seed',entity='Order',entityId=o.id,createdAt=start)
    if not owner and not password and not os.getenv('SALON_ADMIN_PASSWORD'):
        (ROOT/'data/first-run.txt').write_text('Login: admin\nPassword: '+initial+'\n',encoding='utf-8')
    return True
