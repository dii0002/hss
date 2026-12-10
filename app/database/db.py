"""SQLite WAL, сыртқы кілттер және біртұтас жазу транзакциясы."""
import os
from pathlib import Path
from contextlib import contextmanager
from sqlalchemy import event, text
from sqlmodel import SQLModel, Session, create_engine, select
from .models import TABLES

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv('SALON_DB', ROOT / 'data/salon.db')).resolve()
DATABASE_URL = os.getenv('SALON_DATABASE_URL', '').strip() or 'sqlite:///' + str(DB_PATH)
if DATABASE_URL.startswith('sqlite:'):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False, 'timeout': 20}, pool_size=15, max_overflow=25)
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=15, max_overflow=25)

@event.listens_for(engine, 'connect')
def configure(connection, _record):
    if engine.dialect.name == 'sqlite':
        connection.execute('PRAGMA foreign_keys=ON')
        connection.execute('PRAGMA busy_timeout=20000')

def init_db():
    if engine.dialect.name == 'sqlite':
        with engine.connect() as conn:
            conn.exec_driver_sql('PRAGMA journal_mode=WAL')
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

class State:
    def __init__(self, session):
        self.session = session
        self.rows = {name: list(session.exec(select(model)).all()) for name, model in TABLES.items()}

    def __getitem__(self, table): return self.rows[table]

    def add(self, table, **values):
        row = TABLES[table].model_validate(values)
        self.rows[table].append(row)
        self.session.add(row)
        # Explicit flush orders foreign keys while all operations remain in one transaction.
        self.session.flush()
        return row

    def remove(self, table, row):
        self.rows[table].remove(row)
        self.session.delete(row)
        self.session.flush()

@contextmanager
def transaction(session, write=False):
    if write:
        # A read performed by authentication must finish before reserving the writer lock.
        session.rollback()
        if session.bind and session.bind.dialect.name == 'sqlite':
            session.exec(text('BEGIN IMMEDIATE'))
    try:
        yield State(session)
        if write: session.commit()
    except Exception:
        session.rollback()
        raise
