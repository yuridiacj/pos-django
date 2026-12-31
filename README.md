# Punto de venta en Django + PostgreSQL

Sistema web de punto de venta desarrollado como proyecto personal de portafolio. Permite vender productos con control de stock y servicios sin stock, con ticket, historial de compras, panel de administración y exportación de ventas para análisis de datos.

![Catálogo](docs/img/catalogo.png)

## Funcionalidades

### Cliente

- Catálogo público de productos y servicios con búsqueda y filtros por categoría y tipo.
- Carrito de invitado: se puede armar sin iniciar sesión y se conserva al ingresar.
- Registro e inicio de sesión con rol cliente.
- Confirmación de compra con forma y método de pago usando claves del catálogo del SAT (`c_FormaPago` y `c_MetodoPago`).
- Ticket con folio consecutivo, partidas, unidad de medida, subtotal, IVA y total.
- Historial de compras en Mi cuenta; cada cliente solo ve sus propios tickets.

![Carrito](docs/img/carrito.png)
![Ticket](docs/img/ticket.png)

### Administrador

- Panel con ventas del día, total vendido, conceptos activos y productos con stock bajo.
- Alta, edición y desactivación de conceptos (productos y servicios) sin borrar el historial.
- Listado de ventas con filtros por estado, forma y método de pago.
- Exportación del detalle de ventas a CSV, lista para Excel o Power BI.

![Panel del administrador](docs/img/panel.png)

## Decisiones de diseño

- **Un solo modelo `Concepto`** con tipo producto/servicio, en lugar de dos modelos casi idénticos. Una restricción en la base de datos garantiza que un servicio nunca tenga stock.
- **Unidades de medida del SAT**: catálogo `UnidadMedida` con claves de `c_ClaveUnidad` (H87 Pieza, ACT Actividad, KGM Kilogramo, etc.), sembrado con un comando propio tipo seeder.
- **Forma y método de pago con claves SAT** como valor guardado, con restricción en base de datos: PPD exige forma 99 (Por definir) y PUE exige una forma de pago real.
- **Venta transaccional**: la confirmación bloquea los conceptos con `select_for_update`, valida stock y descuenta en una sola transacción; o se completa toda la venta o no se descuenta nada.
- **Ticket histórico**: cada partida guarda tipo, nombre, unidad y precio al momento de la venta, así los cambios posteriores del catálogo no alteran tickets anteriores.
- **Precios sin IVA** en el catálogo; el carrito y el ticket muestran subtotal, IVA del 16% y total, con decimales exactos (`Decimal`), nunca flotantes.
- **Roles con grupos de Django** (`administrador` y `cliente`) y un decorador propio: sin sesión manda a ingresar, un cliente recibe 403 en el panel.

## Tecnologías

- Python 3.15 y Django 6.1
- PostgreSQL 18
- Plantillas de Django con Bootstrap 5
- Pruebas automáticas con el framework de pruebas de Django

## Cómo correrlo localmente

Requisitos: Python 3.12 o superior y PostgreSQL.

```powershell
git clone https://github.com/yuridiacj/pos-django.git
cd pos-django
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Crea en PostgreSQL un usuario y una base de datos, copia .env.example como .env y ajusta los valores. Después:
python manage.py migrate
python manage.py crear_grupos
python manage.py cargar_datos_demo
python manage.py createsuperuser
python manage.py runserver
Abre http://127.0.0.1:8000/ para ver el catálogo.

Pruebas
python manage.py test tienda
Las 12 pruebas cubren totales e IVA, descuento de stock, venta sin stock rechazada, ticket histórico, restricciones de base de datos, carrito de invitado, privacidad entre clientes, candado del panel y exportación a CSV. El usuario de PostgreSQL necesita permiso CREATEDB para la base de datos de prueba.
Estructura
tienda/
  models.py        Categoria, UnidadMedida, Concepto, Venta, DetalleVenta
  carrito.py       Lógica del carrito en sesión y totales con IVA
  ventas.py        Confirmación de compra transaccional
  panel.py         Vistas del administrador y exportación a CSV
  views.py         Catálogo, carrito, registro, ticket e historial
  forms.py         Registro, confirmación de compra y conceptos
  tests.py         Pruebas automáticas
  management/commands/
    crear_grupos.py       Grupos administrador y cliente
    cargar_datos_demo.py  Unidades SAT, categorías y conceptos demo

Alcance y siguiente fase
Es un proyecto de portafolio: no procesa pagos reales ni timbra CFDI. 
La siguiente fase contempla indicadores de ventas en el sistema, dashboard en Power BI a partir del CSV exportado, cancelación de ventas con reposición de stock y una API REST con Django REST Framework.

Autor
Dulce Yuridia Cárdenas Jaramillo — Desarrolladora Backend Python.
LinkedIn · GitHub
undefined