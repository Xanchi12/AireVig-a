from datetime import date, datetime, time, timedelta

from django.db.models import Avg, Count, Max, Min
from django.db.models.functions import TruncDate
from django.utils import timezone

from .constants import CONTAMINANTES, NIVELES
from .models import Estacion, Medicion, Umbral


def ahora():
    return timezone.localtime(timezone.now()) if timezone.is_aware(timezone.now()) else timezone.now()


def umbrales_actuales():
    return {u.contaminante: u for u in Umbral.objects.all()}


def clasificar(contaminante, valor, umbrales=None):
    """Devuelve el nivel de calidad del aire para un valor y contaminante."""
    if valor is None:
        return {"clave": "sin-dato", **NIVELES["sin-dato"]}
    umbral = (umbrales or umbrales_actuales()).get(contaminante)
    if umbral is None:
        return {"clave": "sin-dato", **NIVELES["sin-dato"]}
    if valor <= umbral.limite_bajo:
        clave = "bajo"
    elif valor <= umbral.limite_medio:
        clave = "moderado"
    elif valor <= umbral.limite_alto:
        clave = "alto"
    else:
        clave = "critico"
    return {"clave": clave, **NIVELES[clave]}


def fin_del_dia(fecha):
    if isinstance(fecha, datetime):
        return fecha
    if isinstance(fecha, date):
        return datetime.combine(fecha, time.max)
    return ahora()


def resumen_estaciones(contaminante, fecha=None, solo_activas=True):
    """Última medición disponible por estación hasta la fecha indicada."""
    umbrales = umbrales_actuales()
    limite = fin_del_dia(fecha) if fecha else ahora()
    estaciones = Estacion.objects.select_related("zona")
    if solo_activas:
        estaciones = estaciones.filter(activa=True)

    filas = []
    for estacion in estaciones:
        medicion = (
            estacion.mediciones.filter(fecha_hora__lte=limite, **{f"{contaminante}__isnull": False})
            .order_by("-fecha_hora")
            .first()
        )
        valor = getattr(medicion, contaminante) if medicion else None
        filas.append(
            {
                "id": estacion.id,
                "codigo": estacion.codigo,
                "nombre": estacion.nombre,
                "lat": estacion.latitud,
                "lng": estacion.longitud,
                "elevacion": estacion.elevacion,
                "zona": estacion.zona.nombre if estacion.zona else None,
                "zona_color": estacion.zona.color if estacion.zona else None,
                "valor": valor,
                "fecha": medicion.fecha_hora.isoformat() if medicion else None,
                "nivel": clasificar(contaminante, valor, umbrales),
            }
        )
    return filas


def estadisticas(qs, contaminante):
    campo = contaminante
    datos = qs.aggregate(
        promedio=Avg(campo),
        minimo=Min(campo),
        maximo=Max(campo),
        registros=Count(campo),
    )
    datos["promedio"] = round(datos["promedio"], 4) if datos["promedio"] is not None else None
    datos["minimo"] = round(datos["minimo"], 4) if datos["minimo"] is not None else None
    datos["maximo"] = round(datos["maximo"], 4) if datos["maximo"] is not None else None
    return datos


def distribucion_niveles(qs, contaminante):
    umbrales = umbrales_actuales()
    valores = qs.exclude(**{f"{contaminante}__isnull": True}).values_list(contaminante, flat=True)
    conteo = {clave: 0 for clave in NIVELES}
    for valor in valores:
        conteo[clasificar(contaminante, valor, umbrales)["clave"]] += 1
    total = sum(conteo.values())
    return [
        {
            "clave": clave,
            "etiqueta": NIVELES[clave]["etiqueta"],
            "color": NIVELES[clave]["color"],
            "total": conteo[clave],
            "porcentaje": round(conteo[clave] * 100 / total, 1) if total else 0,
        }
        for clave in ["bajo", "moderado", "alto", "critico", "sin-dato"]
    ]


def serie_diaria(contaminante, dias=30, estacion=None):
    desde = ahora() - timedelta(days=dias - 1)
    qs = Medicion.objects.filter(fecha_hora__gte=desde, **{f"{contaminante}__isnull": False})
    if estacion:
        qs = qs.filter(estacion=estacion)
    filas = (
        qs.annotate(dia=TruncDate("fecha_hora"))
        .values("dia")
        .annotate(promedio=Avg(contaminante))
        .order_by("dia")
    )
    datos = {fila["dia"].isoformat(): round(fila["promedio"], 4) for fila in filas}
    etiquetas = [(desde.date() + timedelta(days=i)).isoformat() for i in range(dias)]
    return {"etiquetas": etiquetas, "valores": [datos.get(dia) for dia in etiquetas]}


def promedios_por_estacion(desde, hasta, contaminante):
    filas = (
        Medicion.objects.filter(
            fecha_hora__date__gte=desde,
            fecha_hora__date__lte=hasta,
            **{f"{contaminante}__isnull": False},
        )
        .values("estacion_id", "estacion__nombre", "estacion__codigo")
        .annotate(promedio=Avg(contaminante), registros=Count(contaminante))
        .order_by("estacion__nombre")
    )
    return [
        {
            "id": fila["estacion_id"],
            "nombre": fila["estacion__nombre"],
            "codigo": fila["estacion__codigo"],
            "promedio": round(fila["promedio"], 4),
            "registros": fila["registros"],
        }
        for fila in filas
    ]


def variacion(actual, anterior):
    if actual is None or anterior in (None, 0):
        return None
    return round((actual - anterior) * 100 / anterior, 1)


def resumen_general(contaminante="pm25", fecha=None):
    filas = resumen_estaciones(contaminante, fecha)
    valores = [f["valor"] for f in filas if f["valor"] is not None]
    criticas = [f for f in filas if f["nivel"]["clave"] in ("alto", "critico")]
    return {
        "filas": filas,
        "promedio": round(sum(valores) / len(valores), 4) if valores else None,
        "maximo": max(valores) if valores else None,
        "minimo": min(valores) if valores else None,
        "con_dato": len(valores),
        "criticas": criticas,
    }
