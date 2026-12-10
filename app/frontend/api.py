import os
import requests

class SalonApi:
    def __init__(self,base=None):
        self.base=(base or os.getenv('BACKEND_URL','http://127.0.0.1:8018')).rstrip('/')
        self.http=requests.Session();self.http.trust_env=False
        self.http.headers['X-Salon-Request']='1'

    def request(self,path,method='GET',data=None,params=None):
        try:
            r=self.http.request(method,self.base+'/api'+path,json=data,params=params,timeout=20)
        except requests.RequestException as exc:raise RuntimeError('Серверге қосылу мүмкін болмады. Қайта көріңіз.') from exc
        if not r.ok:
            try:message=r.json().get('error','Әрекет орындалмады.')
            except ValueError:message='Әрекет орындалмады.'
            raise RuntimeError(message)
        return r.json() if r.content and 'application/json' in r.headers.get('Content-Type','') else r.content
