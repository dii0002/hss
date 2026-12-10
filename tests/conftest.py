import os
from pathlib import Path
import pytest
from sqlalchemy import event
from sqlmodel import SQLModel,Session,create_engine
from fastapi.testclient import TestClient
os.environ.setdefault('SALON_DB',str(Path(__file__).parent.parent/'data/test-runtime.db'))
from app.main import app
from app.database.db import get_session
from app.database.seed_data import seed
from app.security import _attempts

PASSWORD='Qazaq-Salon-Test2026!'

@pytest.fixture
def db(tmp_path):
    engine=create_engine('sqlite:///'+str(tmp_path/'test.db'),connect_args={'check_same_thread':False,'timeout':20})
    @event.listens_for(engine,'connect')
    def fk(connection,record):connection.execute('PRAGMA foreign_keys=ON')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:seed(s,demo=True,password=PASSWORD)
    def dependency():
        with Session(engine) as s:yield s
    app.dependency_overrides[get_session]=dependency;_attempts.clear()
    yield engine
    app.dependency_overrides.clear();engine.dispose()

@pytest.fixture
def client(db):
    return TestClient(app,headers={'X-Salon-Request':'1'})

@pytest.fixture
def admin(client):
    assert client.post('/api/auth/login',json={'login':'admin','password':PASSWORD}).status_code==200
    return client

def logged(login):
    c=TestClient(app,headers={'X-Salon-Request':'1'})
    assert c.post('/api/auth/login',json={'login':login,'password':PASSWORD}).status_code==200
    return c
