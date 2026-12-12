from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .constants import CONTAMINANTES, ROLES
from .models import Estacion, Medicion, Meteorologia, Umbral, Zona

CLASE_CONTROL = "form-control"
CLASE_SELECT = "form-select"


class EstiloFormMixin:
    """Aplica clases CSS y atributos coherentes a todos los campos."""

    def aplicar_estilos(self):
        for nombre, campo in self.fields.items():
            widget = campo.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", CLASE_SELECT)
            else:
                widget.attrs.setdefault("class", CLASE_CONTROL)
            if isinstance(widget, forms.DateInput):
                widget.input_type = "date"
            if isinstance(widget, forms.DateTimeInput):
                widget.input_type = "datetime-local"
                widget.format = "%Y-%m-%dT%H:%M"
            if campo.required:
                widget.attrs.setdefault("required", "required")


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Usuario",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Tu usuario", "autofocus": True}),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Tu contraseña"}),
    )


class EstacionForm(EstiloFormMixin, forms.ModelForm):
    class Meta:
        model = Estacion
        fields = ["codigo", "nombre", "descripcion", "latitud", "longitud", "elevacion", "zona", "activa"]
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
            "latitud": forms.NumberInput(attrs={"step": "0.000001", "placeholder": "4.648600"}),
            "longitud": forms.NumberInput(attrs={"step": "0.000001", "placeholder": "-74.062000"}),
            "elevacion": forms.NumberInput(attrs={"step": "1", "placeholder": "2620"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aplicar_estilos()
        self.fields["zona"].empty_label = "Sin zona asignada"
        self.fields["activa"].help_text = "Las estaciones inactivas no aparecen en los mapas ni reportes."

    def clean_latitud(self):
        valor = self.cleaned_data["latitud"]
        if not -90 <= valor <= 90:
            raise forms.ValidationError("La latitud debe estar entre -90 y 90.")
        return valor

    def clean_longitud(self):
        valor = self.cleaned_data["longitud"]
        if not -180 <= valor <= 180:
            raise forms.ValidationError("La longitud debe estar entre -180 y 180.")
        return valor


class MedicionForm(EstiloFormMixin, forms.ModelForm):
    class Meta:
        model = Medicion
        fields = ["estacion", "fecha_hora", "pm25", "pm10", "no2", "so2", "co", "o3", "observaciones"]
        widgets = {
            "fecha_hora": forms.DateTimeInput(),
            "observaciones": forms.Textarea(attrs={"rows": 2, "placeholder": "Observaciones opcionales"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aplicar_estilos()
        self.fields["estacion"].queryset = Estacion.objects.filter(activa=True)
        for clave, meta in CONTAMINANTES.items():
            self.fields[clave].label = f"{meta['nombre']} ({meta['unidad']})"
            self.fields[clave].required = False
        if not self.instance.pk:
            self.fields["fecha_hora"].initial = None
        self.fields["fecha_hora"].widget.attrs["data-now"] = "data-now"

    def clean(self):
        datos = super().clean()
        if not any(datos.get(clave) is not None for clave in CONTAMINANTES):
            raise forms.ValidationError("Registra al menos el valor de un contaminante.")
        return datos


class MeteorologiaForm(EstiloFormMixin, forms.ModelForm):
    class Meta:
        model = Meteorologia
        fields = [
            "estacion",
            "fecha_hora",
            "temperatura_c",
            "viento_velocidad_ms",
            "viento_direccion_grados",
            "humedad_relativa",
        ]
        widgets = {"fecha_hora": forms.DateTimeInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aplicar_estilos()
        self.fields["estacion"].queryset = Estacion.objects.filter(activa=True)
        self.fields["fecha_hora"].widget.attrs["data-now"] = "data-now"

    def clean(self):
        datos = super().clean()
        variables = ["temperatura_c", "viento_velocidad_ms", "viento_direccion_grados", "humedad_relativa"]
        if not any(datos.get(v) is not None for v in variables):
            raise forms.ValidationError("Registra al menos una variable meteorológica.")
        direccion = datos.get("viento_direccion_grados")
        if direccion is not None and not 0 <= direccion <= 360:
            raise forms.ValidationError("La dirección del viento debe estar entre 0 y 360 grados.")
        humedad = datos.get("humedad_relativa")
        if humedad is not None and not 0 <= humedad <= 100:
            raise forms.ValidationError("La humedad relativa debe estar entre 0 y 100 %.")
        return datos


class ZonaForm(EstiloFormMixin, forms.ModelForm):
    class Meta:
        model = Zona
        fields = ["nombre", "descripcion", "color", "poligono"]
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
            "color": forms.TextInput(attrs={"type": "color", "class": "form-control form-control-color"}),
            "poligono": forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aplicar_estilos()
        self.fields["poligono"].required = False

    def clean_poligono(self):
        poligono = self.cleaned_data.get("poligono") or []
        if isinstance(poligono, str):
            raise forms.ValidationError("El polígono no tiene un formato válido.")
        if len(poligono) < 3:
            raise forms.ValidationError("Dibuja un polígono con al menos tres puntos sobre el mapa.")
        return poligono


class UmbralForm(EstiloFormMixin, forms.ModelForm):
    class Meta:
        model = Umbral
        fields = ["limite_bajo", "limite_medio", "limite_alto"]

    def clean(self):
        datos = super().clean()
        bajo, medio, alto = datos.get("limite_bajo"), datos.get("limite_medio"), datos.get("limite_alto")
        if None not in (bajo, medio, alto) and not (0 <= bajo < medio < alto):
            raise forms.ValidationError("Los límites deben ser crecientes: bajo < moderado < alto.")
        return datos


class UsuarioCrearForm(EstiloFormMixin, UserCreationForm):
    rol = forms.ChoiceField(choices=[(k, v["nombre"]) for k, v in ROLES.items()], label="Rol")
    first_name = forms.CharField(label="Nombres", max_length=150, required=False)
    last_name = forms.CharField(label="Apellidos", max_length=150, required=False)
    email = forms.EmailField(label="Correo electrónico", required=False)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aplicar_estilos()
        self.order_fields(["username", "first_name", "last_name", "email", "rol", "password1", "password2"])

    def save(self, commit=True):
        usuario = super().save(commit=commit)
        if commit:
            usuario.perfil.rol = self.cleaned_data["rol"]
            usuario.perfil.save()
        return usuario


class UsuarioEditarForm(EstiloFormMixin, forms.ModelForm):
    rol = forms.ChoiceField(choices=[(k, v["nombre"]) for k, v in ROLES.items()], label="Rol")
    nueva_password = forms.CharField(
        label="Nueva contraseña",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Déjala vacía para conservar la contraseña actual.",
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.aplicar_estilos()
        if self.instance.pk:
            self.fields["rol"].initial = getattr(self.instance.perfil, "rol", "consulta")

    def clean_nueva_password(self):
        valor = self.cleaned_data.get("nueva_password")
        if valor and len(valor) < 8:
            raise forms.ValidationError("La contraseña debe tener al menos 8 caracteres.")
        return valor

    def save(self, commit=True):
        usuario = super().save(commit=commit)
        if commit:
            usuario.perfil.rol = self.cleaned_data["rol"]
            usuario.perfil.save()
            if self.cleaned_data.get("nueva_password"):
                usuario.set_password(self.cleaned_data["nueva_password"])
                usuario.save(update_fields=["password"])
        return usuario
