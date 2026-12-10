from datetime import timedelta
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
import io,json,uuid
import pytest
from sqlmodel import Session,select,SQLModel
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from openpyxl import load_workbook
from app.database.models import User,SalonService,ServiceCategory,Appointment,Order,Payment,now
from app.database.db import transaction
from app.services.salon import money,reprice
from app.security import verify_password,COOKIE
from tests.conftest import logged,PASSWORD

def service_payload(**extra):
    return {'serviceCode':'TEST-SVC','categoryId':1,'name':'Қазақша сынақ қызметі','description':'Оқу сынағы','basePrice':1250.50,'durationMinutes':30,'isActive':True,**extra}

def booking(**extra):
    day=(now()+timedelta(days=3)).replace(hour=11,minute=0,second=0,microsecond=0)
    return {'clientId':8,'masterId':3,'workplaceId':1,'startsAt':day.isoformat(),'serviceIds':[1],**extra}

def test_public_catalog_is_original(client):
    r=client.get('/api/public/catalog');assert r.status_code==200
    d=r.json();assert len(d['services'])==10 and len(d['masters'])==5
    assert d['services'][0]['basePrice']==5000 and d['masters'][0]['fullName']=='Әли Бекенұлы'
    assert 'passwordHash' not in r.text and 'phoneNumber' not in r.text

def test_schema_and_foreign_keys(db):
    assert len(SQLModel.metadata.tables)==18
    assert sum(len(t.foreign_keys) for t in SQLModel.metadata.tables.values())==26
    with Session(db) as s:
        assert s.exec(text('PRAGMA foreign_key_check')).all()==[]
        assert len(s.exec(select(User)).all())==27
        svc=s.get(SalonService,1);assert svc.category.name and svc.appointmentLinks

def test_complete_crud(admin):
    created=admin.post('/api/services',json=service_payload());assert created.status_code==201
    ident=created.json()['id'];assert admin.get(f'/api/services/{ident}').status_code==200
    updated=admin.put(f'/api/services/{ident}',json=service_payload(basePrice=2000));assert updated.status_code==200
    partial=admin.patch(f'/api/services/{ident}',json={'basePrice':2300});assert partial.status_code==200 and partial.json()['name']=='Қазақша сынақ қызметі'
    assert admin.delete(f'/api/services/{ident}').status_code==204
    assert admin.get(f'/api/services/{ident}').status_code==404
    assert admin.patch(f'/api/services/{ident}',json={'basePrice':2500}).status_code==404

@pytest.mark.parametrize('value',[0,1000000])
def test_price_boundaries(admin,value):assert admin.post('/api/services',json=service_payload(basePrice=value)).status_code==201

@pytest.mark.parametrize('change',[{'basePrice':-1},{'basePrice':1000001},{'durationMinutes':4},{'durationMinutes':601},{'name':''},{'basePrice':'NaN'}])
def test_invalid_service_validation(admin,change):assert admin.post('/api/services',json=service_payload(**change)).status_code==422

def test_empty_and_malformed_json(admin):
    assert admin.post('/api/services',json={}).status_code==422
    bad=admin.post('/api/services',content='{"name":',headers={'Content-Type':'application/json'});assert bad.status_code==400
    assert 'Traceback' not in bad.text and 'SELECT' not in bad.text

def test_patch_null_and_empty_rejected(admin):
    assert admin.patch('/api/services/1',json={'basePrice':None}).status_code==400
    assert admin.patch('/api/services/1',json={}).status_code==400

def test_safe_filtering(client):
    r=client.get('/api/services',params={'search':'Ерлер','min_price':0,'max_price':100000});assert r.status_code==200 and r.json()
    assert client.get('/api/services',params={'search':"' OR 1=1 --"}).json()==[]
    assert client.get('/api/services',params={'min_price':9000,'max_price':100}).status_code==400

def test_referenced_service_cannot_be_deleted(admin):assert admin.delete('/api/services/1').status_code==409

def test_uniqueness(admin):
    assert admin.post('/api/services',json=service_payload()).status_code==201
    assert admin.post('/api/services',json=service_payload()).status_code==409

def test_database_crud_and_rollback(db):
    with Session(db) as s:
        row=ServiceCategory(name='Сынақ санаты');s.add(row);s.commit();s.refresh(row);ident=row.id
        assert s.get(ServiceCategory,ident).name=='Сынақ санаты'
        row.name='Жаңартылған санат';s.add(row);s.commit();assert s.get(ServiceCategory,ident).name=='Жаңартылған санат'
        s.delete(row);s.commit();assert s.get(ServiceCategory,ident) is None
        count=len(s.exec(select(ServiceCategory)).all())
        with pytest.raises(IntegrityError):
            s.add(ServiceCategory(name='Кері қайту'));s.flush()
            s.add(SalonService(name='Қате қызмет',serviceCode='BAD-FK',categoryId=999999,basePrice=100,durationMinutes=30));s.commit()
        s.rollback();assert len(s.exec(select(ServiceCategory)).all())==count
        assert not s.exec(select(SalonService).where(SalonService.serviceCode=='BAD-FK')).all()

def test_registration_forces_client_and_hash(client,db):
    payload={'fullName':'Айдос Нұрланұлы','phoneNumber':'+77001112233','email':'aidos@example.invalid','password':PASSWORD}
    forbidden=client.post('/api/auth/register',json={**payload,'roleId':1});assert forbidden.status_code==422
    response=client.post('/api/auth/register',json=payload);assert response.status_code==201
    assert 'HttpOnly' in response.headers['set-cookie'] and 'SameSite=strict' in response.headers['set-cookie']
    assert client.get('/api/bootstrap').json()['me']['roleId']==4
    with Session(db) as s:
        user=s.get(User,response.json()['id']);assert user.passwordHash!=PASSWORD and verify_password(PASSWORD,user.passwordHash)

@pytest.mark.parametrize('password',['','short','1234567890','aaaaaaaaaaaa'])
def test_weak_password_rejected(client,password):
    r=client.post('/api/auth/register',json={'fullName':'Айдос Нұрланұлы','phoneNumber':'+77001112233','email':'aidos@example.invalid','password':password})
    assert r.status_code in (400,422)
    assert password=='' or password not in r.text

def test_bad_login_and_anonymous(client):
    assert client.post('/api/auth/login',json={'login':'admin','password':'wrong'}).status_code==401
    assert client.get('/api/bootstrap').status_code==401
    assert client.get('/api/reports').status_code==401

def test_csrf_origin_and_header(admin):
    assert admin.post('/api/services',json=service_payload(),headers={'X-Salon-Request':'0'}).status_code==403
    assert admin.post('/api/services',json=service_payload(),headers={'Origin':'https://example.invalid'}).status_code==403

def test_role_restrictions(db):
    c=logged('client1');m=logged('master1')
    for session in (c,m):
        assert session.get('/api/reports').status_code==403
        assert session.get('/api/reports/excel').status_code==403
        assert session.post('/api/services',json=service_payload()).status_code==403
    assert all(x['clientId']==8 for x in c.get('/api/bootstrap').json()['appointments'])
    d=m.get('/api/bootstrap').json();assert d['payments']==[] and all(x['masterId']==3 for x in d['appointments'])
    assert 'passwordHash' not in json.dumps(d)

def test_booking_and_conflicts(db):
    c=logged('client1');other=logged('client2')
    r=c.post('/api/appointments',json=booking(clientId=9));assert r.status_code==201,r.text
    d=c.get('/api/bootstrap').json();assert next(a for a in d['appointments'] if a['id']==r.json()['id'])['clientId']==8
    assert c.post('/api/appointments',json=booking()).status_code==409
    assert other.post('/api/appointments',json=booking(workplaceId=2)).status_code==409
    assert other.post('/api/appointments',json=booking(masterId=4)).status_code==409

def test_concurrent_booking_is_atomic(admin):
    def send(_):return admin.post('/api/appointments',json=booking()).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(send,range(2)))
    assert sorted(codes)==[201,409]

def test_reschedule_version_and_ownership(db):
    c=logged('client1');other=logged('client2');created=c.post('/api/appointments',json=booking()).json();ident=created['id']
    new=booking(startsAt=(now()+timedelta(days=3)).replace(hour=14,minute=0,second=0,microsecond=0).isoformat(),version=1)
    assert c.put(f'/api/appointments/{ident}',json=new).status_code==200
    assert c.put(f'/api/appointments/{ident}',json=new).status_code==409
    assert other.put(f'/api/appointments/{ident}/status',json={'status':'Cancelled','version':2}).status_code==403
    assert other.get('/api/public/slots',params={'date':new['startsAt'][:10],'serviceIds':'1','appointmentId':ident}).status_code==403
    assert c.put(f'/api/appointments/{ident}/status',json={'status':'Cancelled','version':2}).status_code==200

def test_payment_idempotency_balance_and_bonus(admin,db):
    created=admin.post('/api/appointments',json=booking()).json();oid=created['orderId'];aid=created['id']
    with Session(db) as s:
        a=s.get(Appointment,aid);o=s.get(Order,oid);a.status=o.currentStatus='Completed';s.add(a);s.add(o);s.commit()
    assert admin.put(f'/api/orders/{oid}/price',json={'materialsPrice':1000,'discountPercent':10}).status_code==200
    payload={'amount':1000,'method':'Kaspi','requestKey':str(uuid.uuid4())}
    assert admin.post(f'/api/orders/{oid}/payments',json=payload).status_code==201
    assert admin.post(f'/api/orders/{oid}/payments',json=payload).json()['duplicate']
    assert admin.post(f'/api/orders/{oid}/payments',json={**payload,'amount':2}).status_code==409
    assert admin.post(f'/api/orders/{oid}/payments',json={**payload,'amount':100000,'requestKey':str(uuid.uuid4())}).status_code==400
    assert admin.put(f'/api/orders/{oid}/price',json={'materialsPrice':0,'discountPercent':0}).status_code==400
    assert admin.post(f'/api/orders/{oid}/payments',json={'amount':4500,'method':'Card','requestKey':str(uuid.uuid4())}).status_code==201
    d=admin.get('/api/bootstrap').json();assert next(o for o in d['orders'] if o['id']==oid)['currentStatus']=='Paid'
    assert len([p for p in d['payments'] if p['orderId']==oid])==2

def test_reports_csv_excel_reconcile(admin):
    d=admin.get('/api/bootstrap').json();r=admin.get('/api/reports').json()
    assert r['revenue']==sum(p['amountPaid'] for p in d['payments'])
    assert sum(x['revenue'] for x in r['daily'])==r['revenue']
    assert r['salesCount']==24 and r['outstanding']==0
    assert admin.get('/api/reports/export').content.startswith(b'\xef\xbb\xbf')
    book=load_workbook(io.BytesIO(admin.get('/api/reports/excel').content),data_only=True)
    assert len(book.sheetnames)==5 and book['Қорытынды']['B5'].value==r['revenue']

def test_report_limits(admin):assert admin.get('/api/reports?from=2000-01-01&to=2100-01-01').status_code==400

def test_logout_revokes_replayed_cookie(admin):
    cookie=admin.cookies.get(COOKIE);assert admin.post('/api/auth/logout').status_code==200
    admin.cookies.set(COOKIE,cookie);assert admin.get('/api/bootstrap').status_code==401

def test_login_rate_limit(client):
    for i in range(15):assert client.post('/api/auth/login',json={'login':'missing','password':'wrong'}).status_code==401
    r=client.post('/api/auth/login',json={'login':'missing','password':'wrong'});assert r.status_code==429 and r.headers['Retry-After']=='60'

def test_password_change_revokes_other_session(db):
    a=logged('client1');b=logged('client1')
    assert a.put('/api/auth/password',json={'currentPassword':PASSWORD,'newPassword':'Zhana-Qupia-2026!'}).status_code==200
    assert b.get('/api/bootstrap').status_code==401

def test_headers_and_static_pages(client):
    r=client.get('/');assert r.status_code==200 and '/site.js' in r.text
    assert r.headers['X-Content-Type-Options']=='nosniff' and 'frame-ancestors' in r.headers['Content-Security-Policy']
    assert client.get('/api/health').headers['Cache-Control']=='no-store'
    assert client.get('/openapi.json').json()['info']['version']=='1.8.0'

@pytest.mark.parametrize('value,expected',[('10.005','10.01'),('0','0.00'),('999.994','999.99')])
def test_money_rounding(value,expected):assert money(Decimal(value))==Decimal(expected)
