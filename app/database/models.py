"""SÄN сайтын негізге алған SQLModel үлгілері. Ақша Decimal түрінде сақталады."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from sqlmodel import SQLModel, Field, Relationship
from pydantic import NaiveDatetime
from sqlalchemy import CheckConstraint, UniqueConstraint, Index

def now():
    return datetime.now(timezone(timedelta(hours=5))).replace(tzinfo=None)

class Role(SQLModel, table=True):
    __tablename__ = "roles"
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(default="", max_length=250, unique=True)
    users: list["User"] = Relationship(back_populates="role")

class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (Index("uq_user_email", "email", unique=True, sqlite_where=__import__("sqlalchemy").text("email <> ''"), mssql_where=__import__("sqlalchemy").text("email <> ''")),)
    id: int | None = Field(default=None, primary_key=True)
    roleId: int = Field(foreign_key='roles.id', index=True)
    fullName: str = Field(default="", max_length=250)
    login: str = Field(default="", max_length=250, unique=True)
    phoneNumber: str = Field(default="", max_length=250, unique=True)
    email: str = Field(default="", max_length=250)
    address: str = Field(default="", max_length=250)
    passwordHash: str = Field(default="", max_length=250)
    sessionNonce: str = Field(default="", max_length=100)
    isActive: bool = Field(default=True)
    specialty: str = Field(default="", max_length=250)
    color: str = Field(default="#5b8277", max_length=250)
    createdAt: NaiveDatetime = Field(default_factory=now)
    role: "Role" = Relationship(back_populates="users")

class ServiceCategory(SQLModel, table=True):
    __tablename__ = "service_categories"
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(default="", max_length=250)
    description: str = Field(default="", max_length=2000)
    services: list["SalonService"] = Relationship(back_populates="category")

class SalonService(SQLModel, table=True):
    __tablename__ = "services"
    __table_args__ = (CheckConstraint('basePrice >= 0 AND basePrice <= 1000000'), CheckConstraint('durationMinutes BETWEEN 5 AND 600'),)
    id: int | None = Field(default=None, primary_key=True)
    serviceCode: str = Field(default="", max_length=250, unique=True)
    categoryId: int = Field(foreign_key='service_categories.id', index=True)
    name: str = Field(default="", max_length=250)
    description: str = Field(default="", max_length=2000)
    basePrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    durationMinutes: int = Field(default=0)
    isActive: bool = Field(default=True)
    category: "ServiceCategory" = Relationship(back_populates="services")
    appointmentLinks: list["AppointmentService"] = Relationship(back_populates="service", sa_relationship_kwargs={"passive_deletes":"all"})

class Workplace(SQLModel, table=True):
    __tablename__ = "workplaces"
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(default="", max_length=250)
    isActive: bool = Field(default=True)

class MasterService(SQLModel, table=True):
    __tablename__ = "master_services"
    __table_args__ = (UniqueConstraint("masterId", "serviceId"),)
    id: int | None = Field(default=None, primary_key=True)
    masterId: int = Field(foreign_key='users.id', index=True)
    serviceId: int = Field(foreign_key='services.id', index=True)

class MasterSchedule(SQLModel, table=True):
    __tablename__ = "master_schedules"
    __table_args__ = (CheckConstraint('dayOfWeek BETWEEN 0 AND 6'), CheckConstraint('startMinute >= 0 AND endMinute <= 1440 AND endMinute > startMinute'), UniqueConstraint("masterId", "dayOfWeek"),)
    id: int | None = Field(default=None, primary_key=True)
    masterId: int = Field(foreign_key='users.id', index=True)
    dayOfWeek: int = Field(default=0)
    startMinute: int = Field(default=600)
    endMinute: int = Field(default=1200)

class Appointment(SQLModel, table=True):
    __tablename__ = "appointments"
    __table_args__ = (CheckConstraint('endsAt > startsAt'), CheckConstraint('version > 0'),)
    id: int | None = Field(default=None, primary_key=True)
    clientId: int = Field(foreign_key='users.id', index=True)
    masterId: int = Field(foreign_key='users.id', index=True)
    workplaceId: int = Field(foreign_key='workplaces.id', index=True)
    startsAt: NaiveDatetime = Field(default_factory=now)
    endsAt: NaiveDatetime = Field(default_factory=now)
    status: str = Field(default="Booked", max_length=250)
    source: str = Field(default="Booking", max_length=250)
    notes: str = Field(default="", max_length=2000)
    createdAt: NaiveDatetime = Field(default_factory=now)
    version: int = Field(default=1)
    serviceLinks: list["AppointmentService"] = Relationship(back_populates="appointment", sa_relationship_kwargs={"passive_deletes":"all"})

class AppointmentService(SQLModel, table=True):
    __tablename__ = "appointment_services"
    __table_args__ = (UniqueConstraint("appointmentId", "serviceId"),)
    id: int | None = Field(default=None, primary_key=True)
    appointmentId: int = Field(foreign_key='appointments.id', index=True)
    serviceId: int = Field(foreign_key='services.id', index=True)
    unitPrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    durationMinutes: int = Field(default=0)
    appointment: "Appointment" = Relationship(back_populates="serviceLinks")
    service: "SalonService" = Relationship(back_populates="appointmentLinks")

class Order(SQLModel, table=True):
    __tablename__ = "orders"
    __table_args__ = (CheckConstraint('finalPrice >= 0'), CheckConstraint('discountPercent BETWEEN 0 AND 100'),)
    id: int | None = Field(default=None, primary_key=True)
    orderNumber: str = Field(default="", max_length=250, unique=True)
    appointmentId: int = Field(foreign_key='appointments.id', index=True, unique=True)
    clientId: int = Field(foreign_key='users.id', index=True)
    masterId: int = Field(foreign_key='users.id', index=True)
    workplaceId: int = Field(foreign_key='workplaces.id', index=True)
    currentStatus: str = Field(default="Booked", max_length=250)
    totalServicesPrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    materialsPrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    discountPercent: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    discountAmount: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    finalPrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    notes: str = Field(default="", max_length=2000)
    createdAt: NaiveDatetime = Field(default_factory=now)
    lineItems: list["OrderItem"] = Relationship(back_populates="order", sa_relationship_kwargs={"passive_deletes":"all"})
    payments: list["Payment"] = Relationship(back_populates="order", sa_relationship_kwargs={"passive_deletes":"all"})

class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint('quantity > 0'), CheckConstraint('unitPrice >= 0'),)
    id: int | None = Field(default=None, primary_key=True)
    orderId: int = Field(foreign_key='orders.id', index=True)
    serviceId: int = Field(foreign_key='services.id', index=True)
    quantity: int = Field(default=1)
    unitPrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    totalPrice: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    order: "Order" = Relationship(back_populates="lineItems")

class OrderStatusHistory(SQLModel, table=True):
    __tablename__ = "order_status_history"
    id: int | None = Field(default=None, primary_key=True)
    orderId: int = Field(foreign_key='orders.id', index=True)
    statusName: str = Field(default="", max_length=250)
    changedByUserId: int = Field(foreign_key='users.id', index=True)
    changedAt: NaiveDatetime = Field(default_factory=now)
    comments: str = Field(default="", max_length=250)

class Payment(SQLModel, table=True):
    __tablename__ = "payments"
    __table_args__ = (CheckConstraint('amountPaid > 0'),)
    id: int | None = Field(default=None, primary_key=True)
    orderId: int = Field(foreign_key='orders.id', index=True)
    amountPaid: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    paymentMethod: str = Field(default="Cash", max_length=250)
    paymentStatus: str = Field(default="Paid", max_length=250)
    paymentDate: NaiveDatetime = Field(default_factory=now)
    receivedByUserId: int = Field(foreign_key='users.id', index=True)
    requestKey: str = Field(default="", max_length=250, unique=True)
    order: "Order" = Relationship(back_populates="payments")

class Expense(SQLModel, table=True):
    __tablename__ = "expenses"
    __table_args__ = (CheckConstraint('amount > 0'),)
    id: int | None = Field(default=None, primary_key=True)
    category: str = Field(default="", max_length=100, index=True)
    description: str = Field(default="", max_length=500)
    amount: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    expenseDate: date = Field(default_factory=lambda: now().date(), index=True)
    isActive: bool = Field(default=True)
    createdByUserId: int = Field(foreign_key='users.id', index=True)
    createdAt: NaiveDatetime = Field(default_factory=now)

class ClientBonus(SQLModel, table=True):
    __tablename__ = "client_bonuses"
    __table_args__ = (CheckConstraint('bonusPoints >= 0'), CheckConstraint('personalDiscountPercent BETWEEN 0 AND 100'),)
    id: int | None = Field(default=None, primary_key=True)
    clientId: int = Field(foreign_key='users.id', index=True, unique=True)
    bonusPoints: int = Field(default=0)
    personalDiscountPercent: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
    lastUpdatedAt: NaiveDatetime = Field(default_factory=now)

class Review(SQLModel, table=True):
    __tablename__ = "reviews"
    __table_args__ = (CheckConstraint('rating BETWEEN 1 AND 5'),)
    id: int | None = Field(default=None, primary_key=True)
    orderId: int = Field(foreign_key='orders.id', index=True, unique=True)
    clientId: int = Field(foreign_key='users.id', index=True)
    rating: int = Field(default=0)
    reviewText: str = Field(default="", max_length=2000)
    createdAt: NaiveDatetime = Field(default_factory=now)

class QueueEntry(SQLModel, table=True):
    __tablename__ = "queue_entries"
    id: int | None = Field(default=None, primary_key=True)
    appointmentId: int = Field(foreign_key='appointments.id', index=True, unique=True)
    status: str = Field(default="Waiting", max_length=250)
    arrivedAt: NaiveDatetime = Field(default_factory=now)
    calledAt: NaiveDatetime | None = Field(default=None)

class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"
    id: int | None = Field(default=None, primary_key=True)
    actorId: int = Field(foreign_key='users.id', index=True)
    action: str = Field(default="", max_length=250)
    entity: str = Field(default="", max_length=250)
    entityId: int = Field(default=0)
    createdAt: NaiveDatetime = Field(default_factory=now)

class AccountSecurity(SQLModel, table=True):
    __tablename__ = "account_security"
    id: int | None = Field(default=None, primary_key=True)
    userId: int = Field(foreign_key='users.id', index=True, unique=True)
    verifiedEmail: str = Field(default="", max_length=250)
    verificationTokenHash: str = Field(default="", max_length=250)
    verificationExpiresAt: NaiveDatetime | None = Field(default=None)
    verificationSentAt: NaiveDatetime | None = Field(default=None)
    resetTokenHash: str = Field(default="", max_length=250)
    resetExpiresAt: NaiveDatetime | None = Field(default=None)
    resetSentAt: NaiveDatetime | None = Field(default=None)

TABLES = {'roles': Role, 'users': User, 'service_categories': ServiceCategory, 'services': SalonService, 'workplaces': Workplace, 'master_services': MasterService, 'master_schedules': MasterSchedule, 'appointments': Appointment, 'appointment_services': AppointmentService, 'orders': Order, 'order_items': OrderItem, 'order_status_history': OrderStatusHistory, 'payments': Payment, 'expenses': Expense, 'client_bonuses': ClientBonus, 'reviews': Review, 'queue_entries': QueueEntry, 'audit_logs': AuditLog, 'account_security': AccountSecurity}
