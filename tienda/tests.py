from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Concepto, UnidadMedida, Venta
from .ventas import ErrorCompra, confirmar_compra

User = get_user_model()


class BasePOS(TestCase):
    def setUp(self):
        self.grupo_cliente, _ = Group.objects.get_or_create(name="cliente")
        self.grupo_admin, _ = Group.objects.get_or_create(name="administrador")

        self.cliente = User.objects.create_user(
            username="cliente1", password="clave-segura-123"
        )
        self.cliente.groups.add(self.grupo_cliente)
        self.otro_cliente = User.objects.create_user(
            username="cliente2", password="clave-segura-123"
        )
        self.otro_cliente.groups.add(self.grupo_cliente)
        self.admin = User.objects.create_user(
            username="admin1", password="clave-segura-123", is_staff=True
        )
        self.admin.groups.add(self.grupo_admin)

        categoria = Categoria.objects.create(nombre="Bebidas")
        pieza = UnidadMedida.objects.create(clave="H87", nombre="Pieza")
        actividad = UnidadMedida.objects.create(clave="ACT", nombre="Actividad")
        self.refresco = Concepto.objects.create(
            categoria=categoria,
            unidad_medida=pieza,
            tipo=Concepto.Tipo.PRODUCTO,
            nombre="Coca-Cola 600 ml",
            precio=Decimal("18.00"),
            stock=24,
        )
        self.entrega = Concepto.objects.create(
            categoria=categoria,
            unidad_medida=actividad,
            tipo=Concepto.Tipo.SERVICIO,
            nombre="Entrega a domicilio",
            precio=Decimal("35.00"),
            stock=0,
        )

    def carrito_demo(self):
        return {str(self.refresco.id): 2, str(self.entrega.id): 1}


class PruebasVenta(BasePOS):
    def test_confirmar_compra_totales_y_descuento_de_stock(self):
        venta = confirmar_compra(
            cliente=self.cliente,
            carrito=self.carrito_demo(),
            forma_pago=Venta.FormaPago.EFECTIVO,
            metodo_pago=Venta.MetodoPago.PUE,
        )
        self.assertEqual(venta.subtotal, Decimal("71.00"))
        self.assertEqual(venta.iva, Decimal("11.36"))
        self.assertEqual(venta.total, Decimal("82.36"))
        self.assertTrue(venta.folio.startswith("V-"))
        self.refresco.refresh_from_db()
        self.assertEqual(self.refresco.stock, 22)
        self.entrega.refresh_from_db()
        self.assertEqual(self.entrega.stock, 0)

    def test_venta_sin_stock_se_rechaza_sin_descontar(self):
        carrito = {str(self.refresco.id): 25}
        with self.assertRaises(ErrorCompra):
            confirmar_compra(
                cliente=self.cliente,
                carrito=carrito,
                forma_pago=Venta.FormaPago.EFECTIVO,
                metodo_pago=Venta.MetodoPago.PUE,
            )
        self.refresco.refresh_from_db()
        self.assertEqual(self.refresco.stock, 24)
        self.assertEqual(Venta.objects.count(), 0)

    def test_ticket_conserva_precio_historico(self):
        venta = confirmar_compra(
            cliente=self.cliente,
            carrito={str(self.refresco.id): 1},
            forma_pago=Venta.FormaPago.EFECTIVO,
            metodo_pago=Venta.MetodoPago.PUE,
        )
        self.refresco.precio = Decimal("99.00")
        self.refresco.nombre = "Nombre cambiado"
        self.refresco.save()
        detalle = venta.detalles.get()
        self.assertEqual(detalle.precio_unitario, Decimal("18.00"))
        self.assertEqual(detalle.nombre, "Coca-Cola 600 ml")
        self.assertEqual(detalle.unidad_clave, "H87")

    def test_servicio_no_puede_tener_stock_en_base_de_datos(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Concepto.objects.create(
                    categoria=self.entrega.categoria,
                    unidad_medida=self.entrega.unidad_medida,
                    tipo=Concepto.Tipo.SERVICIO,
                    nombre="Servicio con stock",
                    precio=Decimal("10.00"),
                    stock=5,
                )

    def test_ppd_exige_forma_por_definir_en_base_de_datos(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Venta.objects.create(
                    cliente=self.cliente,
                    folio="V-PRUEBA",
                    subtotal=Decimal("100.00"),
                    iva=Decimal("16.00"),
                    total=Decimal("116.00"),
                    forma_pago=Venta.FormaPago.EFECTIVO,
                    metodo_pago=Venta.MetodoPago.PPD,
                )


class PruebasVistas(BasePOS):
    def test_registro_crea_cliente_en_grupo_cliente(self):
        respuesta = self.client.post(
            reverse("tienda:registro"),
            {
                "username": "nuevo",
                "email": "nuevo@example.com",
                "password1": "clave-segura-456",
                "password2": "clave-segura-456",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        usuario = User.objects.get(username="nuevo")
        self.assertTrue(usuario.groups.filter(name="cliente").exists())
        self.assertFalse(usuario.is_staff)

    def test_carrito_de_invitado_sobrevive_al_iniciar_sesion(self):
        self.client.post(
            reverse("tienda:agregar_al_carrito", args=[self.refresco.id]),
            {"cantidad": 2},
        )
        self.client.login(username="cliente1", password="clave-segura-123")
        respuesta = self.client.get(reverse("tienda:carrito"))
        self.assertContains(respuesta, "Coca-Cola 600 ml")
        self.assertContains(respuesta, "$36.00")

    def test_agregar_mas_que_el_stock_marca_error(self):
        respuesta = self.client.post(
            reverse("tienda:agregar_al_carrito", args=[self.refresco.id]),
            {"cantidad": 25},
            follow=True,
        )
        self.assertContains(respuesta, "Solo hay 24 en existencia")

    def test_cliente_no_ve_ticket_ajeno(self):
        venta = confirmar_compra(
            cliente=self.cliente,
            carrito={str(self.refresco.id): 1},
            forma_pago=Venta.FormaPago.EFECTIVO,
            metodo_pago=Venta.MetodoPago.PUE,
        )
        self.client.login(username="cliente2", password="clave-segura-123")
        respuesta = self.client.get(reverse("tienda:ticket", args=[venta.folio]))
        self.assertEqual(respuesta.status_code, 404)

    def test_confirmar_exige_sesion(self):
        self.client.post(
            reverse("tienda:agregar_al_carrito", args=[self.refresco.id]),
            {"cantidad": 1},
        )
        respuesta = self.client.get(reverse("tienda:confirmar"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/ingresar/", respuesta.url)

    def test_panel_solo_para_administrador(self):
        self.client.login(username="cliente1", password="clave-segura-123")
        respuesta = self.client.get(reverse("tienda:panel"))
        self.assertEqual(respuesta.status_code, 403)

        self.client.login(username="admin1", password="clave-segura-123")
        respuesta = self.client.get(reverse("tienda:panel"))
        self.assertEqual(respuesta.status_code, 200)

    def test_exportar_csv_solo_administrador(self):
        confirmar_compra(
            cliente=self.cliente,
            carrito=self.carrito_demo(),
            forma_pago=Venta.FormaPago.EFECTIVO,
            metodo_pago=Venta.MetodoPago.PUE,
        )
        self.client.login(username="admin1", password="clave-segura-123")
        respuesta = self.client.get(reverse("tienda:panel_exportar_csv"))
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode("utf-8-sig")
        self.assertIn("folio,fecha,cliente", contenido)
        self.assertIn("Coca-Cola 600 ml", contenido)
        self.assertIn("H87", contenido)