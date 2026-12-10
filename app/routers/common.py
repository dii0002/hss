from datetime import datetime,date
from decimal import Decimal
from pydantic import BaseModel
from fastapi.responses import JSONResponse

def plain(value):
    if isinstance(value,BaseModel):return plain(value.model_dump(mode='python'))
    if isinstance(value,dict):return {k:plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [plain(v) for v in value]
    if isinstance(value,Decimal):return float(value)
    if isinstance(value,(datetime,date)):return value.isoformat()
    return value

def emit(value,status=200):return JSONResponse(plain(value),status_code=status)
