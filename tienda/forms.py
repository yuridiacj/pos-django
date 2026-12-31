from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Venta, Concepto

User = get_user_model()


class RegistroClienteForm(UserCreationForm):
    email = forms.EmailField(label="Correo electrónico")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]
        labels = {"username": "Usuario"}

class ConfirmarCompraForm(forms.Form):
    forma_pago = forms.ChoiceField(
        label="Forma de pago",
        choices=Venta.FormaPago.choices,
        initial=Venta.FormaPago.EFECTIVO,
    )
    metodo_pago = forms.ChoiceField(
        label="Método de pago",
        choices=Venta.MetodoPago.choices,
        initial=Venta.MetodoPago.PUE,
    )

    def clean(self):
        datos = super().clean()
        forma = datos.get("forma_pago")
        metodo = datos.get("metodo_pago")
        if metodo == Venta.MetodoPago.PPD and forma != Venta.FormaPago.POR_DEFINIR:
            raise forms.ValidationError(
                "Con método PPD la forma de pago debe ser 99 - Por definir."
            )
        if metodo == Venta.MetodoPago.PUE and forma == Venta.FormaPago.POR_DEFINIR:
            raise forms.ValidationError(
                "Con método PUE debes elegir la forma de pago real."
            )
        return datos


class ConceptoForm(forms.ModelForm):
    class Meta:
        model = Concepto
        fields = [
            "categoria",
            "unidad_medida",
            "tipo",
            "nombre",
            "descripcion",
            "precio",
            "stock",
            "activo",
        ]
        labels = {
            "categoria": "Categoría",
            "unidad_medida": "Unidad de medida",
            "descripcion": "Descripción",
        }

    def clean(self):
        datos = super().clean()
        if datos.get("tipo") == Concepto.Tipo.SERVICIO and datos.get("stock"):
            raise forms.ValidationError("Un servicio no lleva stock; déjalo en 0.")
        return datos
