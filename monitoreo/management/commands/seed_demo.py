"""Genera datos de demostración realistas para el monitor de calidad del aire."""

import math
import random
from datetime import datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from monitoreo.models import Estacion, Medicion, Meteorologia, Perfil, Umbral, Zona

ZONAS = [
    {
        "nombre": "Zona Norte",
        "color": "#0d9488",
        "descripcion": "Corredor norte de la ciudad, influenciado por tráfico y viento regional.",
        "poligono": [[4.790, -74.120], [4.790, -73.930], [4.660, -73.930], [4.660, -74.105]],
    },
    {
        "nombre": "Zona Centro",
        "color": "#2563eb",
        "descripcion": "Área densamente urbanizada con alta actividad comercial y vehicular.",
        "poligono": [[4.685, -74.105], [4.685, -74.030], [4.595, -74.030], [4.595, -74.115]],
    },
    {
        "nombre": "Zona Sur",
        "color": "#f59e0b",
        "descripcion": "Zona residencial e industrial del sur de la ciudad.",
        "poligono": [[4.605, -74.190], [4.605, -74.080], [4.515, -74.080], [4.515, -74.190]],
    },
    {
        "nombre": "Zona Occidente",
        "color": "#7c3aed",
        "descripcion": "Corredor occidental con industria, aeropuerto y tráfico pesado.",
        "poligono": [[4.725, -74.210], [4.725, -74.110], [4.615, -74.110], [4.615, -74.210]],
    },
]

ESTACIONES = [
    ("EST-001", "Kennedy", 4.6285, -74.1540, 2550, "Zona Occidente", 1.38, "Estación urbana de fondo, influenciada por tráfico pesado y actividad industrial."),
    ("EST-002", "Puente Aranda", 4.6320, -74.1170, 2560, "Zona Occidente", 1.32, "Estación industrial y de tráfico, una de las zonas históricamente más exigidas."),
    ("EST-003", "Fontibón", 4.6680, -74.1460, 2545, "Zona Occidente", 1.22, "Estación próxima al aeropuerto y al corredor logístico occidental."),
    ("EST-004", "Centro - Museo", 4.5980, -74.0760, 2640, "Zona Centro", 1.02, "Estación urbana de fondo en el centro histórico."),
    ("EST-005", "Chapinero", 4.6480, -74.0620, 2620, "Zona Centro", 1.08, "Estación comercial y residencial con alta densidad vehicular."),
    ("EST-006", "Suba", 4.7410, -74.0840, 2570, "Zona Norte", 0.90, "Estación residencial del noroccidente, con influencia de vías arteriales."),
    ("EST-007", "Usaquén", 4.6950, -74.0310, 2650, "Zona Norte", 0.86, "Estación residencial y comercial del nororiente."),
    ("EST-008", "Tunjuelito", 4.5760, -74.1300, 2580, "Zona Sur", 1.20, "Estación con influencia de industria, canteras y tráfico de carga."),
    ("EST-009", "La Calera - Fondo", 4.7200, -73.9700, 2750, "Zona Norte", 0.46, "Estación de fondo regional, representa aire limpio de referencia."),
    ("EST-010", "Cerro Oriental", 4.6600, -74.0200, 2850, "Zona Centro", 0.55, "Estación temporalmente fuera de servicio."),
]

UMBRALES = {
    "pm25": ("µg/m³", 15, 35, 55),
    "pm10": ("µg/m³", 30, 60, 100),
    "no2": ("ppm", 0.02, 0.04, 0.08),
    "so2": ("ppm", 0.01, 0.03, 0.06),
    "co": ("ppm", 1.0, 3.0, 6.0),
    "o3": ("ppm", 0.03, 0.06, 0.10),
}

USUARIOS = [
    ("admin", "Administrador", "del Sistema", "admin@monitoraire.local", "administrador", "admin123", True),
    ("tecnico", "Laura", "Técnica Ambiental", "tecnico@monitoraire.local", "tecnico", "tecnico123", False),
    ("analista", "Carlos", "Analista Ambiental", "analista@monitoraire.local", "analista", "analista123", False),
    ("consulta", "María", "Usuario de Consulta", "consulta@monitoraire.local", "consulta", "consulta123", False),
]


def campana(hora, centro, ancho):
    return math.exp(-((hora - centro) ** 2) / (2 * ancho ** 2))


class Command(BaseCommand):
    help = "Crea zonas, estaciones, umbrales, usuarios y 45 días de datos de demostración."

    def handle(self, *args, **options):
        random.seed(2026)
        self.stdout.write("Creando usuarios y umbrales...")

        for username, nombres, apellidos, correo, rol, password, es_admin in USUARIOS:
            usuario, _ = User.objects.update_or_create(
                username=username,
                defaults={
                    "first_name": nombres,
                    "last_name": apellidos,
                    "email": correo,
                    "is_staff": es_admin,
                    "is_superuser": es_admin,
                    "is_active": True,
                },
            )
            usuario.set_password(password)
            usuario.save()
            perfil, _ = Perfil.objects.get_or_create(usuario=usuario)
            perfil.rol = rol
            perfil.save()

        for contaminante, (unidad, bajo, medio, alto) in UMBRALES.items():
            Umbral.objects.update_or_create(
                contaminante=contaminante,
                defaults={"unidad": unidad, "limite_bajo": bajo, "limite_medio": medio, "limite_alto": alto},
            )

        self.stdout.write("Creando zonas...")
        zonas = {}
        for datos in ZONAS:
            zona, _ = Zona.objects.update_or_create(
                nombre=datos["nombre"],
                defaults={"color": datos["color"], "descripcion": datos["descripcion"], "poligono": datos["poligono"]},
            )
            zonas[zona.nombre] = zona

        self.stdout.write("Creando estaciones...")
        estaciones = []
        for codigo, nombre, lat, lng, elevacion, zona_nombre, factor, descripcion in ESTACIONES:
            estacion, _ = Estacion.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "descripcion": descripcion,
                    "latitud": lat,
                    "longitud": lng,
                    "elevacion": elevacion,
                    "zona": zonas.get(zona_nombre),
                    "activa": codigo != "EST-010",
                },
            )
            estaciones.append((estacion, factor))

        self.stdout.write("Limpiando mediciones anteriores...")
        Medicion.objects.all().delete()
        Meteorologia.objects.all().delete()

        fin = timezone.now().replace(minute=0, second=0, microsecond=0)
        inicio = (fin - timedelta(days=44)).replace(hour=0, minute=0, second=0, microsecond=0)

        fechas = []
        fecha = inicio
        while fecha <= fin:
            fechas.append(fecha)
            fecha += timedelta(hours=3)

        mediciones = []
        meteorologias = []
        activas = [(e, f) for e, f in estaciones if e.activa]
        total_dias = max((fin.date() - inicio.date()).days, 1)

        for estacion, factor in activas:
            for fecha in fechas:
                hora = fecha.hour + fecha.minute / 60
                dia = (fecha.date() - inicio.date()).days
                dia_semana = fecha.weekday()
                fin_semana = 0.78 if dia_semana >= 5 else 1.0
                viernes = 1.08 if dia_semana == 4 else 1.0
                episodio = 1.0
                if 12 <= dia <= 14 or 31 <= dia <= 33:
                    episodio = 1.55
                trafico = 0.55 + 0.55 * campana(hora, 8, 2.2) + 0.32 * campana(hora, 19, 2.6)
                ruido = random.uniform(0.86, 1.14)
                estacional = 1.0 + 0.08 * math.sin(dia / total_dias * 2 * math.pi)

                pm25 = 7.5 + 27 * factor * trafico * fin_semana * viernes * episodio * estacional * ruido
                pm25 = max(4.5, pm25)
                pm10 = max(pm25 * 1.45, pm25 * 1.65 + random.uniform(2, 9))
                no2 = max(0.004, 0.007 + 0.026 * factor * trafico * episodio * random.uniform(0.85, 1.15))
                so2 = max(0.001, 0.003 + 0.007 * factor * episodio * random.uniform(0.7, 1.3))
                co = max(0.12, 0.22 + 1.05 * factor * trafico * episodio * random.uniform(0.8, 1.2))
                o3 = max(
                    0.008,
                    0.012
                    + 0.055
                    * (0.35 + 0.65 * campana(hora, 15, 3.2))
                    * (0.75 + 0.25 * factor)
                    * random.uniform(0.8, 1.2),
                )

                valores = {
                    "pm25": round(pm25, 1),
                    "pm10": round(pm10, 1),
                    "no2": round(no2, 4),
                    "so2": round(so2, 4),
                    "co": round(co, 3),
                    "o3": round(o3, 4),
                }
                # Pérdidas ocasionales de datos, como en una red real.
                for clave in valores:
                    if random.random() < 0.035:
                        valores[clave] = None

                mediciones.append(
                    Medicion(
                        estacion=estacion,
                        fecha_hora=fecha,
                        observaciones="Dato de demostración" if random.random() < 0.03 else "",
                        **valores,
                    )
                )

                temperatura = 12.5 + 5.5 * math.sin((hora - 8) * math.pi / 12) + random.uniform(-0.8, 0.8)
                viento = max(0.4, 1.0 + 2.4 * campana(hora, 14, 4) + random.uniform(-0.4, 0.8))
                direccion = (115 + 55 * math.sin(dia / 5) + random.uniform(-35, 35)) % 360
                humedad = min(96, max(38, 92 - (temperatura - 9) * 4.2 + random.uniform(-5, 5)))

                meteorologias.append(
                    Meteorologia(
                        estacion=estacion,
                        fecha_hora=fecha,
                        temperatura_c=round(temperatura, 1),
                        viento_velocidad_ms=round(viento, 1),
                        viento_direccion_grados=round(direccion, 0),
                        humedad_relativa=round(humedad, 0),
                    )
                )

        Medicion.objects.bulk_create(mediciones, batch_size=1000)
        Meteorologia.objects.bulk_create(meteorologias, batch_size=1000)

        self.stdout.write(self.style.SUCCESS("Datos de demostración generados:"))
        self.stdout.write(f"  Zonas: {Zona.objects.count()}")
        self.stdout.write(f"  Estaciones: {Estacion.objects.count()} ({Estacion.objects.filter(activa=True).count()} activas)")
        self.stdout.write(f"  Mediciones: {Medicion.objects.count()}")
        self.stdout.write(f"  Observaciones meteorológicas: {Meteorologia.objects.count()}")
        self.stdout.write("  Usuarios: admin/admin123 · tecnico/tecnico123 · analista/analista123 · consulta/consulta123")
