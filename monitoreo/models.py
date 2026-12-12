from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .constants import CONTAMINANTES, ROLES


class Perfil(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    rol = models.CharField(max_length=20, choices=[(k, v["nombre"]) for k, v in ROLES.items()], default="consulta")
    telefono = models.CharField("teléfono", max_length=30, blank=True)

    class Meta:
        verbose_name = "perfil"
        verbose_name_plural = "perfiles"

    def __str__(self):
        return f"{self.usuario.get_full_name() or self.usuario.username} · {self.get_rol_display()}"


@receiver(post_save, sender=User)
def crear_perfil(sender, instance, created, **kwargs):
    if created:
        rol = "administrador" if instance.is_superuser else "consulta"
        Perfil.objects.create(usuario=instance, rol=rol)


class Zona(models.Model):
    nombre = models.CharField(max_length=120, unique=True)
    descripcion = models.TextField(blank=True)
    color = models.CharField(max_length=7, default="#0d9488")
    poligono = models.JSONField(default=list, blank=True, help_text="Lista de puntos [latitud, longitud]")
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "zona"
        verbose_name_plural = "zonas"

    def __str__(self):
        return self.nombre

    @property
    def centro(self):
        puntos = [p for p in (self.poligono or []) if isinstance(p, (list, tuple)) and len(p) >= 2]
        if not puntos:
            return None
        return [sum(float(p[0]) for p in puntos) / len(puntos), sum(float(p[1]) for p in puntos) / len(puntos)]


class Estacion(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    latitud = models.FloatField(validators=[MinValueValidator(-90)])
    longitud = models.FloatField(validators=[MinValueValidator(-180)])
    elevacion = models.FloatField("elevación (m s. n. m.)")
    zona = models.ForeignKey(Zona, on_delete=models.SET_NULL, null=True, blank=True, related_name="estaciones")
    activa = models.BooleanField(default=True)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "estación"
        verbose_name_plural = "estaciones"

    def __str__(self):
        return f"{self.codigo} · {self.nombre}"

    def ultima_medicion(self, contaminante=None):
        qs = self.mediciones.all()
        if contaminante:
            qs = qs.filter(**{f"{contaminante}__isnull": False})
        return qs.order_by("-fecha_hora").first()


class Medicion(models.Model):
    estacion = models.ForeignKey(Estacion, on_delete=models.CASCADE, related_name="mediciones")
    fecha_hora = models.DateTimeField(db_index=True)
    pm25 = models.FloatField("PM2.5 (µg/m³)", null=True, blank=True, validators=[MinValueValidator(0)])
    pm10 = models.FloatField("PM10 (µg/m³)", null=True, blank=True, validators=[MinValueValidator(0)])
    no2 = models.FloatField("NO₂ (ppm)", null=True, blank=True, validators=[MinValueValidator(0)])
    so2 = models.FloatField("SO₂ (ppm)", null=True, blank=True, validators=[MinValueValidator(0)])
    co = models.FloatField("CO (ppm)", null=True, blank=True, validators=[MinValueValidator(0)])
    o3 = models.FloatField("O₃ (ppm)", null=True, blank=True, validators=[MinValueValidator(0)])
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_hora"]
        verbose_name = "medición"
        verbose_name_plural = "mediciones"
        indexes = [models.Index(fields=["estacion", "fecha_hora"])]

    def __str__(self):
        return f"{self.estacion.codigo} · {self.fecha_hora:%Y-%m-%d %H:%M}"

    @property
    def valores(self):
        return [(clave, getattr(self, clave)) for clave in CONTAMINANTES if getattr(self, clave) is not None]


class Meteorologia(models.Model):
    estacion = models.ForeignKey(Estacion, on_delete=models.CASCADE, related_name="meteorologias")
    fecha_hora = models.DateTimeField(db_index=True)
    temperatura_c = models.FloatField("temperatura (°C)", null=True, blank=True)
    viento_velocidad_ms = models.FloatField("velocidad del viento (m/s)", null=True, blank=True, validators=[MinValueValidator(0)])
    viento_direccion_grados = models.FloatField("dirección del viento (°)", null=True, blank=True, validators=[MinValueValidator(0)])
    humedad_relativa = models.FloatField("humedad relativa (%)", null=True, blank=True, validators=[MinValueValidator(0)])
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_hora"]
        verbose_name = "observación meteorológica"
        verbose_name_plural = "observaciones meteorológicas"

    def __str__(self):
        return f"{self.estacion.codigo} · {self.fecha_hora:%Y-%m-%d %H:%M}"

    @property
    def direccion_cardinal(self):
        grados = self.viento_direccion_grados
        if grados is None:
            return "—"
        puntos = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
        return puntos[int((grados % 360) / 45 + 0.5) % 8]


class Umbral(models.Model):
    contaminante = models.CharField(max_length=10, unique=True, choices=[(k, v["nombre"]) for k, v in CONTAMINANTES.items()])
    unidad = models.CharField(max_length=15)
    limite_bajo = models.FloatField("límite bajo")
    limite_medio = models.FloatField("límite moderado")
    limite_alto = models.FloatField("límite alto")

    class Meta:
        ordering = ["contaminante"]
        verbose_name = "umbral"
        verbose_name_plural = "umbrales"

    def __str__(self):
        return f"Umbrales {self.get_contaminante_display()}"

    @property
    def rangos(self):
        return [
            {"nivel": "bajo", "desde": 0, "hasta": self.limite_bajo},
            {"nivel": "moderado", "desde": self.limite_bajo, "hasta": self.limite_medio},
            {"nivel": "alto", "desde": self.limite_medio, "hasta": self.limite_alto},
            {"nivel": "critico", "desde": self.limite_alto, "hasta": None},
        ]
