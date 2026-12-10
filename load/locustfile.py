"""Тек өзіміздің оқшауланған оқу серверіне арналған оқу сценарийі."""
from datetime import datetime,timedelta
from locust import HttpUser,task,between

class SalonVisitor(HttpUser):
    wait_time=between(.4,1.2)
    @task(5)
    def catalogue(self):self.client.get('/api/public/catalog',name='Каталог')
    @task(3)
    def services(self):self.client.get('/api/services',params={'min_price':0,'max_price':30000},name='Қызметтерді сүзу')
    @task(2)
    def availability(self):
        day=(datetime.now()+timedelta(days=3)).date().isoformat()
        self.client.get('/api/public/slots',params={'date':day,'serviceIds':'1','masterId':3},name='Бос уақыт')
