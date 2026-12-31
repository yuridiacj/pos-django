from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Concepto, Venta


User = get_user_model()


def _bootstrapify(form):
    """Aplica clases Bootstrap a los widgets del formulario."""
    for name, field in form.fields.items():
        widget = field.widget
        existing = widget.attrs.get("class", "")
        if isinstance(widget, forms.CheckboxInput):
            classes = "form-check-input"
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            classes = "form-select"
        else:
            classes = "form-control"
        widget.attrs["class"] = (existing + " " + classes).strip()
        if not widget.attrs.get("placeholder") and field.label:
            # No poner placeholder en selects/checkboxes/passwords
            if not isinstance(widget, (forms.Select, forms.SelectMultiple, forms.CheckboxInput)):
                if "password" not in name:
                    widget.attrs.setdefault("placeholder", field.label)
    return form


class RegistroClienteForm(UserCreationForm):
    email = forms.EmailField(label="Correo electrónico")

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]
        labels = {"username": "Usuario"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrapify(self)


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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrapify(self)

    def clean(self):
        datos = super().clean()
        forma = datos.get("forma_pago")
        metodo = datos.get("metodo_pago")
        if metodo == Venta.MetodoPago.PPD and forma != Venta.FormaPago.POR_DEFINIR:
            raise forms.ValidationError(
                "Con método de pago a crédito la forma de pago debe ser 'Por definir'."
            )
        if metodo == Venta.MetodoPago.PUE and forma == Venta.FormaPago.POR_DEFINIR:
            raise forms.ValidationError(
                "Con método de pago de contado debes elegir una forma de pago real (no 'Por definir')."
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
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
            "precio": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
            "stock": forms.NumberInput(attrs={"min": "0", "step": "1"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrapify(self)

    def clean(self):
        datos = super().clean()
        if datos.get("tipo") == Concepto.Tipo.SERVICIO and datos.get("stock"):
            raise forms.ValidationError("Un servicio no lleva stock; déjalo en 0.")
        return datos
