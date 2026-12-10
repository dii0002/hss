import secrets,re
from fastapi import APIRouter,Depends,Request,Response
from sqlmodel import Session,select
from ..database.db import get_session,transaction
from ..database.models import User
from .. import schemas as p
from ..security import actor,optional_actor,rate_limit,require,phone,hash_password,verify_password,password_rule,sign_in,COOKIE
from ..services.salon import log
from .common import emit

router=APIRouter(prefix='/api/auth',tags=['Кіру және аккаунт'])
# Equal-cost verification for unknown accounts.
DUMMY=hash_password(secrets.token_urlsafe(18))

@router.post('/login')
def login(r:p.Login,request:Request,session:Session=Depends(get_session)):
    rate_limit(request);key=r.login.lower();digits='+'+re.sub(r'\D','',key)
    u=session.exec(select(User).where((User.login==key)|(User.email==key)|((User.phoneNumber==digits) if re.fullmatch(r'[+\d\s()-]+',key) else False))).first()
    valid=verify_password(r.password,u.passwordHash if u else DUMMY)
    require(u is not None and u.isActive and valid,'Кіру деректері дұрыс емес.',401)
    response=emit({'ok':True});sign_in(response,u);return response

@router.post('/register',status_code=201)
def register(r:p.Register,request:Request,session:Session=Depends(get_session)):
    rate_limit(request);password_rule(r.password);number=phone(r.phoneNumber)
    with transaction(session,True) as s:
        require(not any(x.phoneNumber==number or x.email.lower()==r.email for x in s['users']),'Телефон немесе пошта тіркелген.',409)
        u=s.add('users',roleId=4,fullName=r.fullName,phoneNumber=number,email=r.email,login='c'+number[1:],passwordHash=hash_password(r.password))
        s.add('client_bonuses',clientId=u.id);log(s,u,'Register','User',u.id)
        response=emit({'id':u.id,'emailSent':False},201);sign_in(response,u)
    return response

@router.post('/logout')
def logout(session:Session=Depends(get_session),u=Depends(actor)):
    u.sessionNonce=secrets.token_hex(16);session.add(u);session.commit()
    response=emit({'ok':True});response.delete_cookie(COOKIE);return response

@router.put('/profile')
def profile(r:p.Profile,session:Session=Depends(get_session),u=Depends(actor)):
    uid=u.id
    with transaction(session,True) as s:
        u=next(x for x in s['users'] if x.id==uid);number=phone(r.phoneNumber)
        require(not any(x.id!=uid and (x.phoneNumber==number or x.email.lower()==r.email) for x in s['users']),'Телефон немесе пошта басқа аккаунтта бар.',409)
        u.fullName=r.fullName;u.phoneNumber=number;u.email=r.email;log(s,u,'Profile','User',uid)
    return emit({'ok':True})

@router.put('/password')
def password(r:p.Password,session:Session=Depends(get_session),u=Depends(actor)):
    require(verify_password(r.currentPassword,u.passwordHash),'Қазіргі құпиясөз дұрыс емес.')
    password_rule(r.newPassword);u.passwordHash=hash_password(r.newPassword);session.add(u);session.commit()
    response=emit({'ok':True});response.delete_cookie(COOKIE);return response
