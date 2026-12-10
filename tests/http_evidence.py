"""Іске қосылған жеке оқу API-сінен нақты жауап хаттамасын жинау."""
import json,os,sys
from pathlib import Path
from urllib.parse import urlsplit
import requests

ROOT=Path(__file__).resolve().parents[1]

def main():
    base=os.getenv('EVIDENCE_URL','http://127.0.0.1:8018')
    if urlsplit(base).hostname not in ('127.0.0.1','localhost'):raise SystemExit('Only isolated loopback servers are allowed.')
    c=requests.Session();c.trust_env=False;c.headers['X-Salon-Request']='1';records=[]
    def call(label,method,path,expected,**kwargs):
        r=c.request(method,base+path,timeout=20,**kwargs)
        try:body=r.json()
        except ValueError:body=r.text[:200]
        records.append(dict(test=label,method=method,path=path,expected=expected,actual=r.status_code,response=body,passed=r.status_code==expected))
        assert r.status_code==expected,(label,r.status_code,r.text[:150])
        return body
    call('Авторизациясыз есеп','GET','/api/reports',401)
    password=os.environ['EVIDENCE_PASSWORD']
    r=c.post(base+'/api/auth/login',json={'login':'admin','password':password},timeout=20);assert r.status_code==200
    call('Қызметті оқу','GET','/api/services/1',200)
    payload={'name':'Хаттама қызметі','serviceCode':'EVIDENCE-SAN','categoryId':1,'basePrice':1500,'durationMinutes':30}
    created=call('Қызмет қосу','POST','/api/services',201,json=payload);ident=created['id']
    call('Толық өзгерту','PUT',f'/api/services/{ident}',200,json={**payload,'basePrice':2000})
    call('Ішінара өзгерту','PATCH',f'/api/services/{ident}',200,json={'basePrice':2500})
    call('Қызметті жою','DELETE',f'/api/services/{ident}',204)
    call('Жоқ нөмір','GET',f'/api/services/{ident}',404)
    call('Бос сұрау','POST','/api/services',422,json={})
    call('Қате JSON','POST','/api/services',400,data='{"name":',headers={'Content-Type':'application/json'})
    call('Теріс баға','POST','/api/services',422,json={**payload,'basePrice':-1})
    call('Жоқ пайдаланушы','PUT','/api/clients/999999',404,json={'fullName':'Айдос Нұрланұлы','phoneNumber':'+77001112233','roleId':4})
    call('Бос пароль','POST','/api/auth/login',422,json={'login':'admin','password':''})
    call('Қате логин','POST','/api/auth/login',401,json={'login':'missing','password':'wrong'})
    call('Әлсіз пароль','POST','/api/auth/register',400,json={'fullName':'Айдос Нұрланұлы','phoneNumber':'+77001112233','email':'aidos@example.invalid','password':'1234567890'})
    call('CSRF тақырыбы жоқ','POST','/api/services',403,json=payload,headers={'X-Salon-Request':'0'})
    c.post(base+'/api/auth/logout',timeout=10)
    (ROOT/'docs/evidence/http-results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(records)} HTTP сценарийі өтті; пароль хаттамаға жазылған жоқ.')

if __name__=='__main__':main()
