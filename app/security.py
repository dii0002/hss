"""Құпиясөз хэші, қолтаңбалы cookie және рөл тексерулері."""
import base64, hashlib, hmac, json, os, re, secrets, struct, time
from collections import defaultdict, deque
from threading import Lock
from pathlib import Path
from fastapi import HTTPException, Depends, Request
from sqlmodel import Session
from .database.db import get_session, DB_PATH
from .database.models import User

COOKIE = 'SanLabs.Session'
_key = None
_key_lock = Lock()
_rate_lock = Lock()
_attempts = defaultdict(deque)

def require(condition, message='Әрекетке рұқсат жоқ.', code=400):
    if not condition: raise HTTPException(code, message)

def hash_password(password):
    salt = secrets.token_bytes(16)
    result = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 600000)
    return 'pbkdf2$600000$' + base64.b64encode(salt).decode() + '$' + base64.b64encode(result).decode()

def verify_password(password, encoded):
    try:
        if encoded.startswith('pbkdf2$'):
            _, rounds, salt, expected = encoded.split('$')
            actual = hashlib.pbkdf2_hmac('sha256', password.encode(), base64.b64decode(salt), int(rounds))
            return hmac.compare_digest(actual, base64.b64decode(expected))
        # Existing owner hash imported from ASP.NET Identity, never its plaintext password.
        blob = base64.b64decode(encoded)
        prf, rounds, saltlen = struct.unpack('>III', blob[1:13])
        if blob[0] != 1 or prf not in (0,1,2) or rounds > 2000000: return False
        expected = blob[13 + saltlen:]
        actual = hashlib.pbkdf2_hmac(['sha1','sha256','sha512'][prf], password.encode(), blob[13:13 + saltlen], rounds, len(expected))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, struct.error): return False

def password_rule(password):
    require(10 <= len(password) <= 200 and not password.isdigit() and len(set(password)) >= 5,
            'Құпиясөз кемінде 10 таңбадан тұрсын; тек сандарды қолданбаңыз.')

def phone(value):
    result = '+' + re.sub(r'\D', '', value)
    require(11 <= len(result) <= 16, 'Телефонды ел кодымен енгізіңіз.')
    return result

def signing_key():
    global _key
    with _key_lock:
        if _key is None:
            path = DB_PATH.with_suffix('.key')
            try:
                with path.open('xb') as f: f.write(secrets.token_bytes(32))
            except FileExistsError: pass
            _key = path.read_bytes()
        return _key

def stamp(user): return hashlib.sha256((user.passwordHash + user.sessionNonce).encode()).hexdigest()

def sign_in(response, user):
    payload = base64.urlsafe_b64encode(json.dumps([user.id, user.roleId, int(time.time())+28800, stamp(user)]).encode()).decode()
    signature = hmac.new(signing_key(), payload.encode(), 'sha256').hexdigest()
    response.set_cookie(COOKIE, payload+'.'+signature, max_age=28800, httponly=True, samesite='strict', secure=os.getenv('SALON_HTTPS')=='1')

def optional_actor(request: Request, session: Session = Depends(get_session)):
    cookie = request.cookies.get(COOKIE, '')
    if not cookie: return None
    try:
        payload, signature = cookie.split('.')
        expected = hmac.new(signing_key(), payload.encode(), 'sha256').hexdigest()
        if not hmac.compare_digest(signature, expected): return None
        uid, role, expires, proof = json.loads(base64.urlsafe_b64decode(payload))
        user = session.get(User, uid)
        if expires <= time.time() or not user or not user.isActive or user.roleId != role or not hmac.compare_digest(stamp(user), proof): return None
        return user
    except (ValueError, TypeError, KeyError): return None

def actor(user=Depends(optional_actor)):
    require(user is not None, 'Аккаунтыңызға кіріңіз.', 401)
    return user

def manager(user=Depends(actor)):
    require(user.roleId in (1,2), 'Бұл бөлімге рұқсатыңыз жоқ.', 403)
    return user

def admin(user=Depends(actor)):
    require(user.roleId == 1, 'Әкімші құқығы қажет.', 403)
    return user

def rate_limit(request):
    key=request.client.host if request.client else 'local'
    with _rate_lock:
        now=time.monotonic()
        # Prune old keys to bound state for long-running instances.
        for old in list(_attempts):
            if not _attempts[old] or now-_attempts[old][-1]>60: del _attempts[old]
        q=_attempts[key]
        while q and now-q[0]>60: q.popleft()
        if len(q)>=15: raise HTTPException(429, 'Әрекет тым көп. Бір минуттан кейін қайталаңыз.', headers={'Retry-After':'60'})
        q.append(now)
