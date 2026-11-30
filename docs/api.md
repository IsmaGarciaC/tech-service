# TechService — Contrato inicial de API REST

**Estado:** clientes, equipos, órdenes de trabajo y `/health` implementados. Autenticación pendiente; las rutas de negocio siguen temporalmente abiertas para desarrollo con datos ficticios.

**Fecha:** 2026-11-30 · **Versión:** 0.4

## 1. Convenciones

- Prefijo `/api/v1`; recursos plurales en inglés y segmentos compuestos en `kebab-case`.
- JSON con campos `snake_case`; fechas en ISO 8601 con desplazamiento/zona UTC.
- Sesión por cookie HTTP-only gestionada en servidor; peticiones que cambian estado protegidas contra CSRF (mecanismo definitivo en etapa auth).
- Endpoints privados requieren autenticación; `/auth/login` es público. `/health` es un endpoint técnico mínimo y no contiene datos del negocio.
- Se utiliza `GET`, `POST` y `PATCH`; sin `DELETE` en el MVP.
- Listados con `limit` (por defecto 20; máximo 100), `offset` (por defecto 0), con orden estable. Las órdenes se presentan desde las más recientes: `created_at DESC, id DESC`.
- Los esquemas finales de entrada/salida se concretarán con Pydantic al implementar cada módulo, manteniendo los campos de `docs/data-model.md`.

## 2. Recursos

| Método | Ruta (tras `/api/v1`) | Operación |
|---|---|---|
| POST | `/customers` | Crear cliente |
| GET | `/customers` | Listar clientes |
| GET | `/customers/{id}` | Obtener cliente |
| PATCH | `/customers/{id}` | Corregir datos |
| POST | `/devices` | Crear equipo para cliente existente |
| GET | `/devices` | Listar / filtrar por `customer_id` |
| GET | `/devices/{id}` | Obtener equipo |
| PATCH | `/devices/{id}` | Corregir datos descriptivos; no transferir propietario |
| POST | `/work-orders` | Crear orden de un equipo existente |
| GET | `/work-orders` | Listar / filtrar por `status`, `customer_id`, `device_id` |
| GET | `/work-orders/{id}` | Consultar orden |
| PATCH | `/work-orders/{id}` | Modificar notas técnicas |
| PATCH | `/work-orders/{id}/status` | Avanzar el estado bajo reglas de negocio |
| POST | `/auth/login` | Iniciar sesión |
| POST | `/auth/logout` | Invalidar sesión |
| GET | `/auth/me` | Consultar cuenta autenticada |

Fuera del prefijo funcional, `GET /health` verifica que la aplicación HTTP responde; inicialmente no requiere base de datos y no revela detalles internos.

## 3. Campos y reglas esenciales

### Customer

Las cuatro rutas de clientes están temporalmente abiertas sin autenticación. Utiliza solo datos ficticios en desarrollo mientras se implementa la sesión.

| Petición | Respuesta |
|---|---|
| `POST /api/v1/customers` | `201` con el cliente creado |
| `GET /api/v1/customers` | `200` con una lista JSON de clientes, incluso si está vacía (`[]`) |
| `GET /api/v1/customers/{id}` | `200` con el cliente o `404` si no existe |
| `PATCH /api/v1/customers/{id}` | `200` con el cliente actualizado o `404` si no existe |

Cada cliente se representa con `id`, `name`, `phone` y `email`. PostgreSQL genera el ID. El parámetro de ruta acepta enteros de 1 a 9223372036854775807.

- Para crear un cliente, envía `name` (1–120 caracteres) y `phone` (1–30, como texto). Se recortan los espacios exteriores y se rechaza el texto vacío. El correo es opcional, admite `null` y, si se proporciona, debe ser válido y tener como máximo 254 caracteres. Se admiten teléfonos y correos compartidos.
- En un `PATCH`, cada campo omitido conserva su valor. Por ejemplo, `{"email":null}` borra el correo y conserva nombre y teléfono. Un objeto vacío (`{}`) devuelve el cliente sin cambios. Proporcionar `null` en `name` o `phone` devuelve `422`.
- Ambos cuerpos de escritura rechazan con `422` el campo `id`, los campos desconocidos y los valores inválidos. Los parámetros de ruta o paginación fuera de rango también devuelven `422`.
- El listado se ordena por `id` ascendente. `limit` admite de 1 a 100 y por defecto vale 20. `offset` admite de 0 a 9223372036854775807 y por defecto vale 0. La respuesta es un array sin total.

### Device

Las rutas de equipos están temporalmente abiertas sin autenticación. Usa datos ficticios en desarrollo. Cada respuesta de equipo contiene `id`, `customer_id`, `device_type`, `brand`, `model` y `serial_number`.

| Petición | Respuesta |
|---|---|
| `POST /api/v1/devices` | `201` con el equipo. Un cliente inexistente devuelve `404`. |
| `GET /api/v1/devices` | `200` con una lista simple en orden ascendente de `id`. |
| `GET /api/v1/devices/{id}` | `200` con el equipo o `404` si no existe. |
| `PATCH /api/v1/devices/{id}` | `200` con el equipo actualizado o `404` si no existe. |

- Al crear, envía el identificador del cliente como entero JSON y un tipo de equipo de 1 a 50 caracteres, por ejemplo `{"customer_id":1,"device_type":"Laptop"}`. Tanto `id` como `customer_id` tienen rango de 1 a 9223372036854775807.
- `brand` admite hasta 80 caracteres y `model` y `serial_number` hasta 120. Son opcionales y su valor por defecto es `null`. Los textos se recortan por los extremos. Un texto opcional compuesto solo por espacios queda como `""`. Los números de serie pueden repetirse, incluso entre distintos clientes.
- En un `PATCH`, los campos omitidos conservan su valor y `{}` devuelve el equipo sin cambios. Por ejemplo, `{"brand":null}` borra la marca. Proporcionar `id` o `customer_id` en un `PATCH` devuelve `422`, incluso si coincide con el valor actual. También se rechazan con `422` los campos desconocidos, el carácter nulo en los textos y un `device_type` vacío o nulo.
- El filtro opcional `customer_id` se aplica antes de paginar. Por ejemplo, `GET /api/v1/devices?customer_id=1&limit=10&offset=0`. Un filtro válido sin coincidencias devuelve `200` con `[]`. El listado admite `limit` de 1 a 100 (por defecto 20) y `offset` de 0 a 9223372036854775807 (por defecto 0). Un parámetro desconocido o fuera de rango devuelve `422`.

### WorkOrder

Las cinco rutas están implementadas y temporalmente abiertas sin autenticación. Cada respuesta contiene `id`, `device_id`, `problem_description`, `status`, `technician_notes`, `created_at` y `delivered_at`.

| Petición | Respuesta |
|---|---|
| `POST /api/v1/work-orders` | `201` con la orden; `404` si no existe el equipo. |
| `GET /api/v1/work-orders` | `200` con una lista JSON, incluso si está vacía. |
| `GET /api/v1/work-orders/{id}` | `200` con la orden o `404`. |
| `PATCH /api/v1/work-orders/{id}` | `200` con las notas actualizadas o `404`. |
| `PATCH /api/v1/work-orders/{id}/status` | `200` con la orden; `404` si no existe o `409` si la transición es inválida. |

- Crear: solo `device_id` y `problem_description`, ambos requeridos. `device_id` debe ser un entero JSON de 1 a 9223372036854775807. La descripción se recorta por los extremos y no puede estar vacía, ser nula ni contener el carácter nulo. El servidor asigna `pending`, `created_at` y notas y entrega nulas.
- Actualizar notas: el cuerpo solo admite `technician_notes` (texto o `null`). Los espacios exteriores se recortan; `null` borra las notas, `""` es válido y `{}` conserva el valor actual. Se rechaza el carácter nulo. No se pueden editar el equipo, la descripción, los identificadores, las fechas ni el estado por esta ruta.
- Cambiar estado: el cuerpo solo admite el campo requerido `status`, por ejemplo `{"status":"in_progress"}`. Solo se permite avance consecutivo `pending → in_progress → ready → delivered`. Saltos, retrocesos, repeticiones y cualquier transición desde `delivered` devuelven `409`. Un valor fuera del conjunto de estados devuelve `422`.
- Al entregar se guarda `delivered_at`; antes de la entrega es `null`. Las fechas se generan en servidor y se devuelven como ISO 8601 con zona horaria.
- Listar: se pueden combinar `status`, `customer_id` y `device_id`; todos los filtros se aplican antes de paginar. Los parámetros `limit` (1–100, por defecto 20) y `offset` (0–9223372036854775807, por defecto 0) devuelven una lista simple, sin total, ordenada por `created_at DESC, id DESC`. Un filtro válido sin coincidencias devuelve `[]`.
- Historial de cliente mediante `GET /api/v1/work-orders?customer_id=5`, incluyendo órdenes entregadas, sin endpoint duplicado.
- Los cuerpos y parámetros desconocidos o inválidos devuelven `422`. No hay endpoints de borrado.

### Ejemplo de transición exitosa

```http
PATCH /api/v1/work-orders/15/status
Content-Type: application/json

{"status":"ready"}
```

Respuesta `200 OK` (representación mínima ilustrativa, no contrato completo):

```json
{"id":15,"status":"ready","delivered_at":null}
```

### Ejemplo de transición inválida

`pending → delivered` devuelve `409 Conflict`:

```json
{"detail":"Cannot transition from pending to delivered"}
```

## 4. Estados HTTP

| Estado | Uso |
|---|---|
| 200 | Lectura o modificación exitosa |
| 201 | Recurso creado |
| 401 | Sin sesión válida |
| 404 | Recurso inexistente |
| 409 | Conflicto de negocio (por ejemplo, transición inválida) |
| 422 | Datos no válidos conforme al esquema |

Se utilizará el formato estándar de errores de FastAPI (`detail`) inicialmente. No se expondrán errores internos de PostgreSQL ni trazas.

## 5. Seguridad, documentación y pruebas

- FastAPI es fuente de la especificación OpenAPI generada una vez implementadas las rutas; este documento registra intención y convenciones.
- Documentación interactiva disponible en desarrollo; evaluar restricción en despliegue real según riesgo.
- Autenticación y autorización deben estar completas antes de usar datos privados reales; la protección de rutas en React no sustituye autorización API.
- El cliente Fetch compartido incluirá cookies y las defensas CSRF requeridas. El despliegue se diseñará preferentemente con un solo origen.
- Probar respuestas `201`, `200`, `401`, `404`, `409`, `422` pertinentes; probar que una petición maliciosa no modifique campos no editables.

## 6. Asuntos intencionadamente diferidos

Los listados de clientes, equipos y órdenes usan listas simples. El cuerpo de login y los detalles del token CSRF se definirán al implementar autenticación.
