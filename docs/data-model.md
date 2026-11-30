# TechService — Modelo de datos

**Estado:** las revisiones `f511a0394d3e`, `2c997572e58f` y `7d42f19ac830` implementan `customers`, `devices` y `work_orders`, respectivamente. Las tablas técnicas de autenticación siguen en diseño.

**Fecha:** 2026-11-30 · **Versión:** 0.4

## 1. Relaciones

```text
Customer (1) ─── (N) Device (1) ─── (N) WorkOrder
```

Cada dispositivo pertenece a un cliente; cada orden pertenece a un dispositivo. El historial de un cliente se deriva de las órdenes de sus dispositivos; **no** existe una tabla adicional de historial.

## 2. Tablas de negocio

### `customers`

| Columna | Tipo PostgreSQL | Regla |
|---|---|---|
| `id` | BIGINT | PK, identidad generada por BD |
| `name` | VARCHAR(120) | NOT NULL; no vacío tras normalizar espacios |
| `phone` | VARCHAR(30) | NOT NULL; texto, no entero; no vacío |
| `email` | VARCHAR(254) | NULL; formato validado si existe |

Ni `phone` ni `email` son únicos globalmente. El nombre no se usa como clave natural.

### `devices`

| Columna | Tipo PostgreSQL | Regla |
|---|---|---|
| `id` | BIGINT | PK, identidad generada por BD |
| `customer_id` | BIGINT | FK NOT NULL → `customers.id`, con índice. La FK impide borrar un cliente con equipos. |
| `device_type` | VARCHAR(50) | NOT NULL; no vacío |
| `brand` | VARCHAR(80) | NULL |
| `model` | VARCHAR(120) | NULL |
| `serial_number` | VARCHAR(120) | NULL; no UNIQUE |

**Política de propiedad:** no cambiar `customer_id` mediante el API. Si un dispositivo cambia de dueño, crear otro registro bajo el nuevo cliente. Pueden existir números de serie repetidos.

### `work_orders`

| Columna | Tipo PostgreSQL | Regla |
|---|---|---|
| `id` | BIGINT | PK, identidad generada por BD |
| `device_id` | BIGINT | FK NOT NULL → `devices.id` |
| `problem_description` | TEXT | NOT NULL; no vacío |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT `pending`, CHECK de valores |
| `technician_notes` | TEXT | NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL, valor inicial automático UTC |
| `delivered_at` | TIMESTAMPTZ | NULL; se establece al entregar |

Valores de `status`: `pending`, `in_progress`, `ready`, `delivered`. `delivered` es terminal.

```text
pending ──→ in_progress ──→ ready ──→ delivered
```

El servicio solo acepta transiciones consecutivas. Al pasar a `delivered` asigna `delivered_at`; antes de ello permanece nulo. Un intento de salto de estado se rechaza (API: 409).

El servicio aplica las transiciones y asigna `delivered_at` en UTC al entregar. La BD garantiza los estados permitidos, las relaciones y la coherencia de la entrega mediante `ck_work_orders_delivery_timestamp`: una orden entregada exige fecha de entrega y los demás estados exigen que sea nula. La migración incluye también un CHECK contra descripciones vacías, timestamps con zona horaria e índice en `device_id`.

## 3. Restricciones transversales

- IDs generados por PostgreSQL; números positivos se validan en contratos de entrada cuando corresponda.
- Claves foráneas con integridad referencial y sin borrado en cascada.
- Sin endpoints de borrado de entidades de negocio en el MVP.
- Pydantic valida formatos, límites y strings con espacios; los servicios verifican asociaciones, existencia y transiciones; PostgreSQL protege los datos fundamentales. Los campos obligatorios de texto necesitan también protección contra valores vacíos en la BD (CHECK o equivalente en migraciones).
- Marcas y tipos de equipo siguen siendo texto, sin tablas catálogo iniciales.
- Fechas almacenadas como instantes con zona horaria (UTC); respuestas ISO 8601.
- Indexar las claves foráneas `devices.customer_id` y `work_orders.device_id`. Evaluar índices adicionales basándose en consultas reales.

## 4. Tablas técnicas (seguridad)

Además de las tres tablas de negocio, `users` y `sessions` brindarán acceso a una cuenta inicial.

- **`users`:** `id` (PK), `username` (único), `password_hash`, `is_active`.
- **`sessions`:** relación con usuario, verificador/hash de sesión, caducidad e información mínima necesaria para revocación.

La forma exacta del token, los nombres/longitudes de columnas auxiliares de sesión y las políticas de expiración se especificarán durante la implementación de autenticación con pruebas. No se almacenará una contraseña en claro ni un token de sesión reutilizable en claro en la base de datos.

## 5. Ejemplos de comportamiento que deberán probarse

1. Cliente con varios dispositivos y dispositivo con varias órdenes.
2. Serie duplicada en equipos de clientes diferentes permitida.
3. Rechazo de `device.customer_id` inexistente y `work_order.device_id` inexistente.
4. Rechazo de textos obligatorios vacíos o compuestos solo por espacios.
5. Orden nueva en `pending`, `delivered_at = NULL`.
6. Avance válido por los cuatro estados; salto de `pending` a `delivered` rechazado.
7. Entrega guarda `delivered_at`; órdenes entregadas visibles en historial.
8. Sin borrado en cascada y sin transferencia de equipo mediante API.

Este documento fija el modelo lógico. Las revisiones de Alembic en `backend/alembic/versions/` registran el esquema implementado.
