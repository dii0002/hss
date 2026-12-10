-- Business intelligence views for the salon system.
-- Execute only inside the dedicated salon database after schema.sql.
IF SCHEMA_ID(N'bi') IS NULL EXEC(N'CREATE SCHEMA bi');
GO

CREATE OR ALTER VIEW bi.vw_payments AS
SELECT
    p.id AS payment_id,
    p.paymentDate AS payment_datetime,
    CONVERT(date, p.paymentDate) AS payment_date,
    p.amountPaid AS amount_kzt,
    p.paymentMethod AS payment_method,
    p.paymentStatus AS payment_status,
    o.id AS order_id,
    o.orderNumber AS order_number,
    c.fullName AS client_name,
    m.fullName AS master_name
FROM dbo.payments AS p
JOIN dbo.orders AS o ON o.id = p.orderId
JOIN dbo.users AS c ON c.id = o.clientId
JOIN dbo.users AS m ON m.id = o.masterId;
GO

CREATE OR ALTER VIEW bi.vw_expenses AS
SELECT
    e.id AS expense_id,
    e.expenseDate AS expense_date,
    e.category AS expense_category,
    e.description AS expense_description,
    e.amount AS amount_kzt,
    u.fullName AS recorded_by
FROM dbo.expenses AS e
LEFT JOIN dbo.users AS u ON u.id = e.createdByUserId
WHERE e.isActive = 1;
GO

CREATE OR ALTER VIEW bi.vw_appointments AS
SELECT
    a.id AS appointment_id,
    CONVERT(date, a.startsAt) AS appointment_date,
    a.startsAt AS starts_at,
    a.endsAt AS ends_at,
    a.status AS appointment_status,
    a.source AS booking_source,
    c.fullName AS client_name,
    m.fullName AS master_name,
    w.name AS workplace_name
FROM dbo.appointments AS a
JOIN dbo.users AS c ON c.id = a.clientId
JOIN dbo.users AS m ON m.id = a.masterId
JOIN dbo.workplaces AS w ON w.id = a.workplaceId;
GO

CREATE OR ALTER VIEW bi.vw_service_sales AS
SELECT
    o.id AS order_id,
    o.orderNumber AS order_number,
    CONVERT(date, a.startsAt) AS service_date,
    s.id AS service_id,
    s.name AS service_name,
    SUM(oi.quantity) AS quantity,
    SUM(oi.totalPrice) AS gross_service_amount_kzt,
    o.currentStatus AS order_status
FROM dbo.order_items AS oi
JOIN dbo.orders AS o ON o.id = oi.orderId
JOIN dbo.appointments AS a ON a.id = o.appointmentId
JOIN dbo.services AS s ON s.id = oi.serviceId
GROUP BY o.id, o.orderNumber, CONVERT(date, a.startsAt), s.id, s.name, o.currentStatus;
GO

CREATE OR ALTER VIEW bi.vw_finance_daily AS
WITH payment_totals AS (
    SELECT CONVERT(date, paymentDate) AS finance_date, SUM(amountPaid) AS revenue_kzt
    FROM dbo.payments
    WHERE paymentStatus = N'Paid'
    GROUP BY CONVERT(date, paymentDate)
), expense_totals AS (
    SELECT expenseDate AS finance_date, SUM(amount) AS expenses_kzt
    FROM dbo.expenses
    WHERE isActive = 1
    GROUP BY expenseDate
)
SELECT
    COALESCE(p.finance_date, e.finance_date) AS finance_date,
    COALESCE(p.revenue_kzt, CONVERT(decimal(14,2), 0)) AS revenue_kzt,
    COALESCE(e.expenses_kzt, CONVERT(decimal(14,2), 0)) AS expenses_kzt,
    COALESCE(p.revenue_kzt, CONVERT(decimal(14,2), 0))
      - COALESCE(e.expenses_kzt, CONVERT(decimal(14,2), 0)) AS recorded_result_kzt
FROM payment_totals AS p
FULL OUTER JOIN expense_totals AS e ON e.finance_date = p.finance_date;
GO
