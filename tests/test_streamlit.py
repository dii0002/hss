from types import SimpleNamespace
from pathlib import Path
from streamlit.testing.v1 import AppTest
from app.frontend.api import SalonApi

ROOT=Path(__file__).resolve().parents[1]

def test_streamlit_service_forms_use_api(admin,monkeypatch):
    def transport(_self,method,url,**kwargs):
        path='/api'+url.split('/api',1)[1]
        r=admin.request(method,path,json=kwargs.get('json'),params=kwargs.get('params'))
        return SimpleNamespace(ok=r.is_success,headers=r.headers,content=r.content,json=r.json)
    monkeypatch.setattr('requests.Session.request',transport)
    at=AppTest.from_file(str(ROOT/'ui.py'),default_timeout=20)
    at.session_state['api']=SalonApi('http://testserver')
    at.session_state['me']=admin.get('/api/bootstrap').json()['me']
    at.run();assert not at.exception and len(at.dataframe)==1
    next(x for x in at.text_input if x.label=='Қызмет іздеу').set_value('Ерлер').run()
    assert not at.exception and len(at.dataframe[0].value)>0
    next(x for x in at.text_input if x.label=='Қызмет іздеу').set_value('').run()
    next(x for x in at.text_input if x.label=='Қызмет атауы').set_value('Шаш күтімі сынағы')
    next(x for x in at.text_input if x.label=='Қызмет коды').set_value('UI-SAN-TEST')
    next(x for x in at.button if x.label=='Қосу').click().run()
    assert not at.exception
    assert any(x['serviceCode']=='UI-SAN-TEST' for x in admin.get('/api/services').json())

def test_streamlit_offline_error(monkeypatch):
    import requests
    def offline(*args,**kwargs):raise requests.ConnectionError('offline')
    monkeypatch.setattr('requests.Session.request',offline)
    at=AppTest.from_file(str(ROOT/'ui.py'),default_timeout=20)
    at.session_state['api']=SalonApi();at.session_state['me']={'roleId':1,'fullName':'Бижанқызы Дидар'}
    at.run();assert not at.exception and 'Серверге қосылу' in at.error[0].value
