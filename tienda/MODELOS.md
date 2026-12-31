# Modelos de la app `tienda`

Fuente: `tienda/models.py`.

## Resumen de relaciones

- `Categoria (1) -> (N) Concepto` (`PROTECT`, `related_name="conceptos"`)
- `UnidadMedida (1) -> (N) Concepto` (`PROTECT`, `related_name="conceptos"`)
- `AUTH_USER_MODEL (1) -> (N) Venta` (`PROTECT`, `related_name="ventas"`, campo `cliente`)
- `Venta (1) -> (N) DetalleVenta` (`CASCADE`, `related_name="detalles"`)
- `Concepto (1) -> (N) DetalleVenta` (`SET_NULL`, `related_name="detalles_venta"`, nullable)

---

## `Categoria`

Clasifica conceptos (productos o servicios).

| Campo | Tipo | Detalle |
|---|---|---|
| `nombre` | `CharField(max_length=80)` | Único (`unique=True`). |
| `descripcion` | `TextField` | Opcional (`blank=True`). |
| `activa` | `BooleanField` | Default `True`. |
| `creada_en` | `DateTimeField` | Se asigna al crear (`auto_now_add=True`). |
| `actualizada_en` | `DateTimeField` | Se actualiza en cada guardado (`auto_now=True`). |

- **Meta:** `ordering = ["nombre"]`, `verbose_name = "categoría"`, `verbose_name_plural = "categorías"`.
- **`__str__`:** retorna `nombre`.

---

## `UnidadMedida`

Unidad en la que se vende un concepto, basada en el catálogo SAT `c_ClaveUnidad`.

| Campo | Tipo | Detalle |
|---|---|---|
| `clave` | `CharField(max_length=10)` | Clave SAT (ej. `H87`, `KGM`, `ACT`). Única (`unique=True`). |
| `nombre` | `CharField(max_length=80)` | Nombre de la unidad. |
| `activa` | `BooleanField` | Default `True`. |

- **Meta:** `ordering = ["nombre"]`, `verbose_name = "unidad de medida"`, `verbose_name_plural = "unidades de medida"`.
- **`__str__`:** retorna `"{clave} - {nombre}"`.

---

## `Concepto`

Representa todo lo vendible: producto (con stock) o servicio (sin stock).

### Choices

`Tipo` (`TextChoices`):
- `PRODUCTO = "producto"` (`"Producto"`)
- `SERVICIO = "servicio"` (`"Servicio"`)

### Campos

| Campo | Tipo | Detalle |
|---|---|---|
| `categoria` | `ForeignKey(Categoria)` | `on_delete=PROTECT`, `related_name="conceptos"`. |
| `unidad_medida` | `ForeignKey(UnidadMedida)` | `on_delete=PROTECT`, `related_name="conceptos"`. |
| `tipo` | `CharField(max_length=20, choices=Tipo.choices)` | Default `Tipo.PRODUCTO`. |
| `nombre` | `CharField(max_length=120)` | Nombre del concepto. |
| `descripcion` | `TextField` | Opcional (`blank=True`). |
| `precio` | `DecimalField(max_digits=10, decimal_places=2)` | Validador `MinValueValidator(Decimal("0.01"))` (mínimo 0.01). |
| `stock` | `PositiveIntegerField` | Default `0`. Solo aplica a productos; un servicio debe tener stock `0`. |
| `activo` | `BooleanField` | Default `True`. |
| `creado_en` | `DateTimeField` | `auto_now_add=True`. |
| `actualizado_en` | `DateTimeField` | `auto_now=True`. |

### Reglas y comportamiento

- **Meta.ordering:** `["nombre"]`.
- **Constraint:** `CheckConstraint` `servicio_sin_stock` con condición `(tipo == "producto") OR (tipo == "servicio" AND stock == 0)`.
  - Impide que un servicio tenga stock distinto de 0.
  - Los productos no tienen restricción adicional de stock por esta constraint (solo el tipo entero positivo del campo).
- **Propiedades:**
  - `es_producto`: `True` cuando `tipo == Tipo.PRODUCTO`.
  - `es_servicio`: `True` cuando `tipo == Tipo.SERVICIO`.
- **`__str__`:** retorna `nombre`.

---

## `Venta`

Cabecera de una venta realizada a un cliente.

### Choices

`Estado` (`TextChoices`):
- `COMPLETADA = "completada"` (`"Completada"`)
- `CANCELADA = "cancelada"` (`"Cancelada"`)

`FormaPago` (`TextChoices`, claves del catálogo SAT `c_FormaPago`; demo con las más comunes):
- `EFECTIVO = "01"` (`"01 - Efectivo"`)
- `TRANSFERENCIA = "03"` (`"03 - Transferencia electrónica de fondos"`)
- `TARJETA_CREDITO = "04"` (`"04 - Tarjeta de crédito"`)
- `TARJETA_DEBITO = "28"` (`"28 - Tarjeta de débito"`)
- `POR_DEFINIR = "99"` (`"99 - Por definir"`)

`MetodoPago` (`TextChoices`, claves del catálogo SAT `c_MetodoPago`):
- `PUE = "PUE"` (`"PUE - Pago en una sola exhibición"`)
- `PPD = "PPD"` (`"PPD - Pago en parcialidades o diferido"`)

### Campos

| Campo | Tipo | Detalle |
|---|---|---|
| `cliente` | `ForeignKey(settings.AUTH_USER_MODEL)` | `on_delete=PROTECT`, `related_name="ventas"`. |
| `folio` | `CharField(max_length=20)` | Único (`unique=True`). |
| `fecha` | `DateTimeField` | Se asigna al crear (`auto_now_add=True`). |
| `subtotal` | `DecimalField(max_digits=12, decimal_places=2)` | Subtotal de la venta. |
| `iva` | `DecimalField(max_digits=12, decimal_places=2)` | IVA de la venta. |
| `total` | `DecimalField(max_digits=12, decimal_places=2)` | Total de la venta. |
| `estado` | `CharField(max_length=20, choices=Estado.choices)` | Default `Estado.COMPLETADA`. |
| `forma_pago` | `CharField(max_length=2, choices=FormaPago.choices)` | Default `FormaPago.EFECTIVO` (`"01"`). |
| `metodo_pago` | `CharField(max_length=3, choices=MetodoPago.choices)` | Default `MetodoPago.PUE`. |

- **Meta:** `ordering = ["-fecha"]` (más recientes primero).
- **Constraint:** `CheckConstraint` `forma_pago_segun_metodo_pago`:
  - `(metodo_pago == "PUE" AND forma_pago != "99") OR (metodo_pago == "PPD" AND forma_pago == "99")`.
  - Con `PUE` (pago en una sola exhibición) debe indicarse una forma de pago real (no `99 - Por definir`).
  - Con `PPD` (pago en parcialidades o diferido) la forma de pago debe ser `99 - Por definir`.
- **`__str__`:** retorna `"Venta {folio}"`.
- **Nota:** `subtotal`, `iva` y `total` se almacenan como valores persistidos; la consistencia entre ellos depende de la lógica que crea/actualiza la venta.

---

## `DetalleVenta`

Renglón de una venta. Guarda una copia (snapshot) de los datos del concepto al momento de vender.

| Campo | Tipo | Detalle |
|---|---|---|
| `venta` | `ForeignKey(Venta)` | `on_delete=CASCADE`, `related_name="detalles"`. Al borrar la venta se eliminan sus detalles. |
| `concepto` | `ForeignKey(Concepto)` | `on_delete=SET_NULL`, `null=True`, `blank=True`, `related_name="detalles_venta"`. Permite conservar el detalle si el concepto se elimina. |
| `tipo` | `CharField(max_length=20, choices=Concepto.Tipo.choices)` | Tipo del concepto al momento de la venta. |
| `nombre` | `CharField(max_length=120)` | Nombre del concepto al momento de la venta. |
| `unidad_clave` | `CharField(max_length=10)` | Clave SAT de la unidad al momento de la venta. |
| `unidad_nombre` | `CharField(max_length=80)` | Nombre de la unidad al momento de la venta. |
| `precio_unitario` | `DecimalField(max_digits=10, decimal_places=2)` | Precio capturado al vender. |
| `cantidad` | `PositiveIntegerField` | Validador `MinValueValidator(1)` (mínimo 1). |
| `importe` | `DecimalField(max_digits=12, decimal_places=2)` | Importe del renglón. |

- **`__str__`:** retorna `"{cantidad} x {nombre}"`.
- **Nota de diseño:** los campos `tipo`, `nombre`, `unidad_clave`, `unidad_nombre` y `precio_unitario` se copian para que cambios posteriores en el catálogo no afecten ventas históricas. La coherencia `importe == precio_unitario * cantidad` no está forzada por constraint en el modelo; depende de la lógica de negocio.
