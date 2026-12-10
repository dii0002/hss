-- Microsoft SQL Server schema
-- Generated from app/database/models.py; do not edit by hand.

CREATE TABLE roles (
	id INTEGER NOT NULL IDENTITY, 
	name VARCHAR(250) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
GO

CREATE TABLE service_categories (
	id INTEGER NOT NULL IDENTITY, 
	name VARCHAR(250) NOT NULL, 
	description VARCHAR(2000) NOT NULL, 
	PRIMARY KEY (id)
);
GO

CREATE TABLE workplaces (
	id INTEGER NOT NULL IDENTITY, 
	name VARCHAR(250) NOT NULL, 
	[isActive] BIT NOT NULL, 
	PRIMARY KEY (id)
);
GO

CREATE TABLE services (
	id INTEGER NOT NULL IDENTITY, 
	[serviceCode] VARCHAR(250) NOT NULL, 
	[categoryId] INTEGER NOT NULL, 
	name VARCHAR(250) NOT NULL, 
	description VARCHAR(2000) NOT NULL, 
	[basePrice] NUMERIC(14, 2) NOT NULL, 
	[durationMinutes] INTEGER NOT NULL, 
	[isActive] BIT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (basePrice >= 0 AND basePrice <= 1000000), 
	CHECK (durationMinutes BETWEEN 5 AND 600), 
	UNIQUE ([serviceCode]), 
	FOREIGN KEY([categoryId]) REFERENCES service_categories (id)
);
GO

CREATE INDEX [ix_services_categoryId] ON services ([categoryId]);
GO

CREATE TABLE users (
	id INTEGER NOT NULL IDENTITY, 
	[roleId] INTEGER NOT NULL, 
	[fullName] VARCHAR(250) NOT NULL, 
	login VARCHAR(250) NOT NULL, 
	[phoneNumber] VARCHAR(250) NOT NULL, 
	email VARCHAR(250) NOT NULL, 
	address VARCHAR(250) NOT NULL, 
	[passwordHash] VARCHAR(250) NOT NULL, 
	[sessionNonce] VARCHAR(100) NOT NULL, 
	[isActive] BIT NOT NULL, 
	specialty VARCHAR(250) NOT NULL, 
	color VARCHAR(250) NOT NULL, 
	[createdAt] DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY([roleId]) REFERENCES roles (id), 
	UNIQUE (login), 
	UNIQUE ([phoneNumber])
);
GO

CREATE INDEX [ix_users_roleId] ON users ([roleId]);
GO

CREATE UNIQUE INDEX uq_user_email ON users (email) WHERE email <> '';
GO

CREATE TABLE account_security (
	id INTEGER NOT NULL IDENTITY, 
	[userId] INTEGER NOT NULL, 
	[verifiedEmail] VARCHAR(250) NOT NULL, 
	[verificationTokenHash] VARCHAR(250) NOT NULL, 
	[verificationExpiresAt] DATETIME NULL, 
	[verificationSentAt] DATETIME NULL, 
	[resetTokenHash] VARCHAR(250) NOT NULL, 
	[resetExpiresAt] DATETIME NULL, 
	[resetSentAt] DATETIME NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY([userId]) REFERENCES users (id)
);
GO

CREATE UNIQUE INDEX [ix_account_security_userId] ON account_security ([userId]);
GO

CREATE TABLE appointments (
	id INTEGER NOT NULL IDENTITY, 
	[clientId] INTEGER NOT NULL, 
	[masterId] INTEGER NOT NULL, 
	[workplaceId] INTEGER NOT NULL, 
	[startsAt] DATETIME NOT NULL, 
	[endsAt] DATETIME NOT NULL, 
	status VARCHAR(250) NOT NULL, 
	source VARCHAR(250) NOT NULL, 
	notes VARCHAR(2000) NOT NULL, 
	[createdAt] DATETIME NOT NULL, 
	version INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (endsAt > startsAt), 
	CHECK (version > 0), 
	FOREIGN KEY([clientId]) REFERENCES users (id), 
	FOREIGN KEY([masterId]) REFERENCES users (id), 
	FOREIGN KEY([workplaceId]) REFERENCES workplaces (id)
);
GO

CREATE INDEX [ix_appointments_clientId] ON appointments ([clientId]);
GO

CREATE INDEX [ix_appointments_masterId] ON appointments ([masterId]);
GO

CREATE INDEX [ix_appointments_workplaceId] ON appointments ([workplaceId]);
GO

CREATE TABLE audit_logs (
	id INTEGER NOT NULL IDENTITY, 
	[actorId] INTEGER NOT NULL, 
	action VARCHAR(250) NOT NULL, 
	entity VARCHAR(250) NOT NULL, 
	[entityId] INTEGER NOT NULL, 
	[createdAt] DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY([actorId]) REFERENCES users (id)
);
GO

CREATE INDEX [ix_audit_logs_actorId] ON audit_logs ([actorId]);
GO

CREATE TABLE client_bonuses (
	id INTEGER NOT NULL IDENTITY, 
	[clientId] INTEGER NOT NULL, 
	[bonusPoints] INTEGER NOT NULL, 
	[personalDiscountPercent] NUMERIC(14, 2) NOT NULL, 
	[lastUpdatedAt] DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (bonusPoints >= 0), 
	CHECK (personalDiscountPercent BETWEEN 0 AND 100), 
	FOREIGN KEY([clientId]) REFERENCES users (id)
);
GO

CREATE UNIQUE INDEX [ix_client_bonuses_clientId] ON client_bonuses ([clientId]);
GO

CREATE TABLE expenses (
	id INTEGER NOT NULL IDENTITY, 
	category VARCHAR(100) NOT NULL, 
	description VARCHAR(500) NOT NULL, 
	amount NUMERIC(14, 2) NOT NULL, 
	[expenseDate] DATETIME NOT NULL, 
	[isActive] BIT NOT NULL, 
	[createdByUserId] INTEGER NOT NULL, 
	[createdAt] DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (amount > 0), 
	FOREIGN KEY([createdByUserId]) REFERENCES users (id)
);
GO

CREATE INDEX ix_expenses_category ON expenses (category);
GO

CREATE INDEX [ix_expenses_createdByUserId] ON expenses ([createdByUserId]);
GO

CREATE INDEX [ix_expenses_expenseDate] ON expenses ([expenseDate]);
GO

CREATE TABLE master_schedules (
	id INTEGER NOT NULL IDENTITY, 
	[masterId] INTEGER NOT NULL, 
	[dayOfWeek] INTEGER NOT NULL, 
	[startMinute] INTEGER NOT NULL, 
	[endMinute] INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (dayOfWeek BETWEEN 0 AND 6), 
	CHECK (startMinute >= 0 AND endMinute <= 1440 AND endMinute > startMinute), 
	UNIQUE ([masterId], [dayOfWeek]), 
	FOREIGN KEY([masterId]) REFERENCES users (id)
);
GO

CREATE INDEX [ix_master_schedules_masterId] ON master_schedules ([masterId]);
GO

CREATE TABLE master_services (
	id INTEGER NOT NULL IDENTITY, 
	[masterId] INTEGER NOT NULL, 
	[serviceId] INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE ([masterId], [serviceId]), 
	FOREIGN KEY([masterId]) REFERENCES users (id), 
	FOREIGN KEY([serviceId]) REFERENCES services (id)
);
GO

CREATE INDEX [ix_master_services_masterId] ON master_services ([masterId]);
GO

CREATE INDEX [ix_master_services_serviceId] ON master_services ([serviceId]);
GO

CREATE TABLE appointment_services (
	id INTEGER NOT NULL IDENTITY, 
	[appointmentId] INTEGER NOT NULL, 
	[serviceId] INTEGER NOT NULL, 
	[unitPrice] NUMERIC(14, 2) NOT NULL, 
	[durationMinutes] INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE ([appointmentId], [serviceId]), 
	FOREIGN KEY([appointmentId]) REFERENCES appointments (id), 
	FOREIGN KEY([serviceId]) REFERENCES services (id)
);
GO

CREATE INDEX [ix_appointment_services_appointmentId] ON appointment_services ([appointmentId]);
GO

CREATE INDEX [ix_appointment_services_serviceId] ON appointment_services ([serviceId]);
GO

CREATE TABLE orders (
	id INTEGER NOT NULL IDENTITY, 
	[orderNumber] VARCHAR(250) NOT NULL, 
	[appointmentId] INTEGER NOT NULL, 
	[clientId] INTEGER NOT NULL, 
	[masterId] INTEGER NOT NULL, 
	[workplaceId] INTEGER NOT NULL, 
	[currentStatus] VARCHAR(250) NOT NULL, 
	[totalServicesPrice] NUMERIC(14, 2) NOT NULL, 
	[materialsPrice] NUMERIC(14, 2) NOT NULL, 
	[discountPercent] NUMERIC(14, 2) NOT NULL, 
	[discountAmount] NUMERIC(14, 2) NOT NULL, 
	[finalPrice] NUMERIC(14, 2) NOT NULL, 
	notes VARCHAR(2000) NOT NULL, 
	[createdAt] DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (finalPrice >= 0), 
	CHECK (discountPercent BETWEEN 0 AND 100), 
	UNIQUE ([orderNumber]), 
	FOREIGN KEY([appointmentId]) REFERENCES appointments (id), 
	FOREIGN KEY([clientId]) REFERENCES users (id), 
	FOREIGN KEY([masterId]) REFERENCES users (id), 
	FOREIGN KEY([workplaceId]) REFERENCES workplaces (id)
);
GO

CREATE UNIQUE INDEX [ix_orders_appointmentId] ON orders ([appointmentId]);
GO

CREATE INDEX [ix_orders_clientId] ON orders ([clientId]);
GO

CREATE INDEX [ix_orders_masterId] ON orders ([masterId]);
GO

CREATE INDEX [ix_orders_workplaceId] ON orders ([workplaceId]);
GO

CREATE TABLE queue_entries (
	id INTEGER NOT NULL IDENTITY, 
	[appointmentId] INTEGER NOT NULL, 
	status VARCHAR(250) NOT NULL, 
	[arrivedAt] DATETIME NOT NULL, 
	[calledAt] DATETIME NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY([appointmentId]) REFERENCES appointments (id)
);
GO

CREATE UNIQUE INDEX [ix_queue_entries_appointmentId] ON queue_entries ([appointmentId]);
GO

CREATE TABLE order_items (
	id INTEGER NOT NULL IDENTITY, 
	[orderId] INTEGER NOT NULL, 
	[serviceId] INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	[unitPrice] NUMERIC(14, 2) NOT NULL, 
	[totalPrice] NUMERIC(14, 2) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (quantity > 0), 
	CHECK (unitPrice >= 0), 
	FOREIGN KEY([orderId]) REFERENCES orders (id), 
	FOREIGN KEY([serviceId]) REFERENCES services (id)
);
GO

CREATE INDEX [ix_order_items_orderId] ON order_items ([orderId]);
GO

CREATE INDEX [ix_order_items_serviceId] ON order_items ([serviceId]);
GO

CREATE TABLE order_status_history (
	id INTEGER NOT NULL IDENTITY, 
	[orderId] INTEGER NOT NULL, 
	[statusName] VARCHAR(250) NOT NULL, 
	[changedByUserId] INTEGER NOT NULL, 
	[changedAt] DATETIME NOT NULL, 
	comments VARCHAR(250) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY([orderId]) REFERENCES orders (id), 
	FOREIGN KEY([changedByUserId]) REFERENCES users (id)
);
GO

CREATE INDEX [ix_order_status_history_changedByUserId] ON order_status_history ([changedByUserId]);
GO

CREATE INDEX [ix_order_status_history_orderId] ON order_status_history ([orderId]);
GO

CREATE TABLE payments (
	id INTEGER NOT NULL IDENTITY, 
	[orderId] INTEGER NOT NULL, 
	[amountPaid] NUMERIC(14, 2) NOT NULL, 
	[paymentMethod] VARCHAR(250) NOT NULL, 
	[paymentStatus] VARCHAR(250) NOT NULL, 
	[paymentDate] DATETIME NOT NULL, 
	[receivedByUserId] INTEGER NOT NULL, 
	[requestKey] VARCHAR(250) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (amountPaid > 0), 
	FOREIGN KEY([orderId]) REFERENCES orders (id), 
	FOREIGN KEY([receivedByUserId]) REFERENCES users (id), 
	UNIQUE ([requestKey])
);
GO

CREATE INDEX [ix_payments_orderId] ON payments ([orderId]);
GO

CREATE INDEX [ix_payments_receivedByUserId] ON payments ([receivedByUserId]);
GO

CREATE TABLE reviews (
	id INTEGER NOT NULL IDENTITY, 
	[orderId] INTEGER NOT NULL, 
	[clientId] INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	[reviewText] VARCHAR(2000) NOT NULL, 
	[createdAt] DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (rating BETWEEN 1 AND 5), 
	FOREIGN KEY([orderId]) REFERENCES orders (id), 
	FOREIGN KEY([clientId]) REFERENCES users (id)
);
GO

CREATE INDEX [ix_reviews_clientId] ON reviews ([clientId]);
GO

CREATE UNIQUE INDEX [ix_reviews_orderId] ON reviews ([orderId]);
GO
