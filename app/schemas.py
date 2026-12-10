from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,allow_inf_nan=False)

class Login(Input):
    login: str=Field(min_length=1,max_length=150)
    password: str=Field(min_length=1,max_length=200)

class Profile(Input):
    fullName: str=Field(min_length=2,max_length=200)
    phoneNumber: str=Field(min_length=10,max_length=25)
    email: str=Field(min_length=3,max_length=150)
    @field_validator('email')
    @classmethod
    def email_valid(cls,v):
        import re
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v): raise ValueError('Пошта дұрыс емес.')
        return v.lower()

class Register(Profile):
    password: str=Field(min_length=10,max_length=200)

class Password(Input):
    currentPassword: str=Field(min_length=1,max_length=200)
    newPassword: str=Field(min_length=10,max_length=200)

class UserEdit(Input):
    fullName: str=Field(min_length=2,max_length=200)
    phoneNumber: str=Field(min_length=10,max_length=25)
    email: str=Field(default='',max_length=150)
    address: str=Field(default='',max_length=200)
    login: str=Field(default='',max_length=80)
    password: str=Field(default='',max_length=200)
    roleId: int=Field(default=4,ge=1,le=4)
    isActive: bool=True
    specialty: str=Field(default='',max_length=200)
    color: str='#47776b'

class ServiceInput(Input):
    serviceCode: str=Field(min_length=2,max_length=50)
    categoryId: int=Field(gt=0)
    name: str=Field(min_length=2,max_length=200)
    description: str=Field(default='',max_length=2000)
    basePrice: Decimal=Field(ge=0,le=1000000,max_digits=12,decimal_places=2)
    durationMinutes: int=Field(ge=5,le=600)
    isActive: bool=True

class ServicePatch(Input):
    name: str | None=Field(default=None,min_length=2,max_length=200)
    description: str | None=Field(default=None,max_length=2000)
    basePrice: Decimal | None=Field(default=None,ge=0,le=1000000,max_digits=12,decimal_places=2)
    durationMinutes: int | None=Field(default=None,ge=5,le=600)
    isActive: bool | None=None

class NameInput(Input):
    name: str=Field(min_length=2,max_length=200)
    description: str=Field(default='',max_length=2000)
    isActive: bool=True

class Booking(Input):
    clientId: int=0
    masterId: int=Field(gt=0)
    workplaceId: int=Field(gt=0)
    startsAt: datetime
    endsAt: datetime | None=None
    serviceIds: list[int]=Field(min_length=1,max_length=10)
    notes: str=Field(default='',max_length=2000)
    source: Literal['Booking','WalkIn']='Booking'
    version: int | None=Field(default=None,gt=0)
    @field_validator('startsAt')
    @classmethod
    def naive(cls,v):
        if v.tzinfo:raise ValueError('UTC+5 жергілікті уақытын белдеусіз енгізіңіз.')
        return v

class Status(Input):
    status: Literal['Booked','Waiting','InProgress','Completed','Paid','Closed','Cancelled','NoShow']
    version: int=Field(gt=0)

class Price(Input):
    materialsPrice: Decimal=Field(ge=0,le=1000000,max_digits=12,decimal_places=2)
    discountPercent: Decimal=Field(ge=0,le=100,decimal_places=2)

class Pay(Input):
    amount: Decimal=Field(gt=0,le=10000000,max_digits=12,decimal_places=2)
    method: Literal['Cash','Card','Kaspi']
    requestKey: str=Field(min_length=36,max_length=36)

class Bonus(Input):
    bonusPoints: int=Field(ge=0,le=1000000)
    personalDiscountPercent: Decimal=Field(ge=0,le=100,decimal_places=2)

class ReviewInput(Input):
    orderId: int=Field(gt=0)
    rating: int=Field(ge=1,le=5)
    reviewText: str=Field(default='',max_length=2000)

class Shift(Input):
    dayOfWeek: int=Field(ge=0,le=6)
    startMinute: int=Field(ge=0,lt=1440)
    endMinute: int=Field(gt=0,le=1440)

class Settings(Input):
    serviceIds: list[int]=Field(max_length=100)
    schedule: list[Shift]=Field(max_length=7)

class ExpenseInput(Input):
    category: str=Field(min_length=2,max_length=100)
    description: str=Field(default='',max_length=500)
    amount: Decimal=Field(gt=0,le=100000000,max_digits=14,decimal_places=2)
    expenseDate: date
