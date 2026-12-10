# Деректер сөздігі

19 кесте, 27 сыртқы кілт. SQLite DDL: `schema.sqlite.sql`; SQL Server DDL: `sqlserver/schema.sql`.

## `roles`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `name` | `VARCHAR(250)` | Иә |  |

## `service_categories`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `name` | `VARCHAR(250)` | Иә |  |
| `description` | `VARCHAR(2000)` | Иә |  |

## `workplaces`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `name` | `VARCHAR(250)` | Иә |  |
| `isActive` | `BOOLEAN` | Иә |  |

## `services`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `serviceCode` | `VARCHAR(250)` | Иә |  |
| `categoryId` | `INTEGER` | Иә | FK → `service_categories.id` |
| `name` | `VARCHAR(250)` | Иә |  |
| `description` | `VARCHAR(2000)` | Иә |  |
| `basePrice` | `NUMERIC(14, 2)` | Иә |  |
| `durationMinutes` | `INTEGER` | Иә |  |
| `isActive` | `BOOLEAN` | Иә |  |

## `users`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `roleId` | `INTEGER` | Иә | FK → `roles.id` |
| `fullName` | `VARCHAR(250)` | Иә |  |
| `login` | `VARCHAR(250)` | Иә |  |
| `phoneNumber` | `VARCHAR(250)` | Иә |  |
| `email` | `VARCHAR(250)` | Иә |  |
| `address` | `VARCHAR(250)` | Иә |  |
| `passwordHash` | `VARCHAR(250)` | Иә |  |
| `sessionNonce` | `VARCHAR(100)` | Иә |  |
| `isActive` | `BOOLEAN` | Иә |  |
| `specialty` | `VARCHAR(250)` | Иә |  |
| `color` | `VARCHAR(250)` | Иә |  |
| `createdAt` | `DATETIME` | Иә |  |

## `account_security`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `userId` | `INTEGER` | Иә | FK → `users.id` |
| `verifiedEmail` | `VARCHAR(250)` | Иә |  |
| `verificationTokenHash` | `VARCHAR(250)` | Иә |  |
| `verificationExpiresAt` | `DATETIME` | Жоқ |  |
| `verificationSentAt` | `DATETIME` | Жоқ |  |
| `resetTokenHash` | `VARCHAR(250)` | Иә |  |
| `resetExpiresAt` | `DATETIME` | Жоқ |  |
| `resetSentAt` | `DATETIME` | Жоқ |  |

## `appointments`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `clientId` | `INTEGER` | Иә | FK → `users.id` |
| `masterId` | `INTEGER` | Иә | FK → `users.id` |
| `workplaceId` | `INTEGER` | Иә | FK → `workplaces.id` |
| `startsAt` | `DATETIME` | Иә |  |
| `endsAt` | `DATETIME` | Иә |  |
| `status` | `VARCHAR(250)` | Иә |  |
| `source` | `VARCHAR(250)` | Иә |  |
| `notes` | `VARCHAR(2000)` | Иә |  |
| `createdAt` | `DATETIME` | Иә |  |
| `version` | `INTEGER` | Иә |  |

## `audit_logs`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `actorId` | `INTEGER` | Иә | FK → `users.id` |
| `action` | `VARCHAR(250)` | Иә |  |
| `entity` | `VARCHAR(250)` | Иә |  |
| `entityId` | `INTEGER` | Иә |  |
| `createdAt` | `DATETIME` | Иә |  |

## `client_bonuses`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `clientId` | `INTEGER` | Иә | FK → `users.id` |
| `bonusPoints` | `INTEGER` | Иә |  |
| `personalDiscountPercent` | `NUMERIC(14, 2)` | Иә |  |
| `lastUpdatedAt` | `DATETIME` | Иә |  |

## `expenses`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `category` | `VARCHAR(100)` | Иә |  |
| `description` | `VARCHAR(500)` | Иә |  |
| `amount` | `NUMERIC(14, 2)` | Иә |  |
| `expenseDate` | `DATE` | Иә |  |
| `isActive` | `BOOLEAN` | Иә |  |
| `createdByUserId` | `INTEGER` | Иә | FK → `users.id` |
| `createdAt` | `DATETIME` | Иә |  |

## `master_schedules`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `masterId` | `INTEGER` | Иә | FK → `users.id` |
| `dayOfWeek` | `INTEGER` | Иә |  |
| `startMinute` | `INTEGER` | Иә |  |
| `endMinute` | `INTEGER` | Иә |  |

## `master_services`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `masterId` | `INTEGER` | Иә | FK → `users.id` |
| `serviceId` | `INTEGER` | Иә | FK → `services.id` |

## `appointment_services`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `appointmentId` | `INTEGER` | Иә | FK → `appointments.id` |
| `serviceId` | `INTEGER` | Иә | FK → `services.id` |
| `unitPrice` | `NUMERIC(14, 2)` | Иә |  |
| `durationMinutes` | `INTEGER` | Иә |  |

## `orders`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `orderNumber` | `VARCHAR(250)` | Иә |  |
| `appointmentId` | `INTEGER` | Иә | FK → `appointments.id` |
| `clientId` | `INTEGER` | Иә | FK → `users.id` |
| `masterId` | `INTEGER` | Иә | FK → `users.id` |
| `workplaceId` | `INTEGER` | Иә | FK → `workplaces.id` |
| `currentStatus` | `VARCHAR(250)` | Иә |  |
| `totalServicesPrice` | `NUMERIC(14, 2)` | Иә |  |
| `materialsPrice` | `NUMERIC(14, 2)` | Иә |  |
| `discountPercent` | `NUMERIC(14, 2)` | Иә |  |
| `discountAmount` | `NUMERIC(14, 2)` | Иә |  |
| `finalPrice` | `NUMERIC(14, 2)` | Иә |  |
| `notes` | `VARCHAR(2000)` | Иә |  |
| `createdAt` | `DATETIME` | Иә |  |

## `queue_entries`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `appointmentId` | `INTEGER` | Иә | FK → `appointments.id` |
| `status` | `VARCHAR(250)` | Иә |  |
| `arrivedAt` | `DATETIME` | Иә |  |
| `calledAt` | `DATETIME` | Жоқ |  |

## `order_items`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `orderId` | `INTEGER` | Иә | FK → `orders.id` |
| `serviceId` | `INTEGER` | Иә | FK → `services.id` |
| `quantity` | `INTEGER` | Иә |  |
| `unitPrice` | `NUMERIC(14, 2)` | Иә |  |
| `totalPrice` | `NUMERIC(14, 2)` | Иә |  |

## `order_status_history`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `orderId` | `INTEGER` | Иә | FK → `orders.id` |
| `statusName` | `VARCHAR(250)` | Иә |  |
| `changedByUserId` | `INTEGER` | Иә | FK → `users.id` |
| `changedAt` | `DATETIME` | Иә |  |
| `comments` | `VARCHAR(250)` | Иә |  |

## `payments`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `orderId` | `INTEGER` | Иә | FK → `orders.id` |
| `amountPaid` | `NUMERIC(14, 2)` | Иә |  |
| `paymentMethod` | `VARCHAR(250)` | Иә |  |
| `paymentStatus` | `VARCHAR(250)` | Иә |  |
| `paymentDate` | `DATETIME` | Иә |  |
| `receivedByUserId` | `INTEGER` | Иә | FK → `users.id` |
| `requestKey` | `VARCHAR(250)` | Иә |  |

## `reviews`

| Баған | Түрі | Міндетті | Кілт / байланыс |
|---|---|---|---|
| `id` | `INTEGER` | Иә | PK |
| `orderId` | `INTEGER` | Иә | FK → `orders.id` |
| `clientId` | `INTEGER` | Иә | FK → `users.id` |
| `rating` | `INTEGER` | Иә |  |
| `reviewText` | `VARCHAR(2000)` | Иә |  |
| `createdAt` | `DATETIME` | Иә |  |
