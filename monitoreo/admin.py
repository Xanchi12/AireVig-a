from django.contrib import admin

from .models import Estacion, Medicion, Meteorologia, Perfil, Umbral, Zona


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("usuario", "rol", "telefono")
    list_filter = ("rol",)
    search_fields = ("usuario__username", "usuario__first_name", "usuario__last_name")


@admin.register(Zona)
class ZonaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "color", "creada_en")
    search_fields = ("nombre",)


@admin.register(Estacion)
class EstacionAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "zona", "latitud", "longitud", "elevacion", "activa")
    list_filter = ("activa", "zona")
    search_fields = ("codigo", "nombre")


@admin.register(Medicion)
class MedicionAdmin(admin.ModelAdmin):
    list_display = ("estacion", "fecha_hora", "pm25", "pm10", "no2", "so2", "co", "o3")
    list_filter = ("estacion",)
    date_hierarchy = "fecha_hora"


@admin.register(Meteorologia)
class MeteorologiaAdmin(admin.ModelAdmin):
    list_display = ("estacion", "fecha_hora", "temperatura_c", "viento_velocidad_ms", "viento_direccion_grados")
    list_filter = ("estacion",)
    date_hierarchy = "fecha_hora"


@admin.register(Umbral)
class UmbralAdmin(admin.ModelAdmin):
    list_display = ("contaminante", "unidad", "limite_bajo", "limite_medio", "limite_alto")
