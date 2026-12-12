import csv
import io
import json
import unicodedata
from datetime import date, datetime, time, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Max, Min
from django.db.models.functions import TruncDate
from django.forms import modelformset_factory
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .constants import CONTAMINANTES, NIVELES, ORDEN_CONTAMINANTES, ROLES
from .forms import (
    EstacionForm,
    LoginForm,
    MedicionForm,
    MeteorologiaForm,
    UmbralForm,
    UsuarioCrearForm,
    UsuarioEditarForm,
    ZonaForm,
)
from .models import Estacion, Medicion, Meteorologia, Umbral, Zona
from .services import (
    ahora,
    clasificar,
    distribucion_niveles,
    estadisticas,
    fin_del_dia,
    promedios_por_estacion,
    resumen_estaciones,
    resumen_general,
    serie_diaria,
    umbrales_actuales,
    variacion,
)


# ---------------------------------------------------------------------------
# Utilidades de permisos y contexto
# ---------------------------------------------------------------------------

def rol_actual(request):
    if request.user.is_superuser:
        return "administrador"
    perfil = getattr(request.user, "perfil", None)
    return perfil.rol if perfil else "consulta"


def roles_permitidos(*roles):
    def decorador(vista):
        @wraps(vista)
        @login_required
        def envoltura(request, *args, **kwargs):
            rol = rol_actual(request)
            if rol == "administrador" or rol in roles:
                return vista(request, *args, **kwargs)
            messages.error(request, "No tienes permisos para realizar esta acción.")
            return redirect("dashboard")

        return envoltura

    return decorador


solo_admin = roles_permitidos()


def contexto_base(request):
    return {
        "rol_usuario": rol_actual(request),
        "puede_editar": rol_actual(request) in ("administrador", "tecnico"),
        "es_admin": rol_actual(request) == "administrador",
        "contaminantes": CONTAMINANTES,
        "orden_contaminantes": ORDEN_CONTAMINANTES,
        "niveles": NIVELES,
        "roles_info": ROLES,
    }


def querystring_sin_page(request):
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


def parse_fecha(valor, defecto):
    if not valor:
        return defecto
    try:
        return datetime.strptime(valor, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return defecto


def contaminante_valido(valor):
    return valor if valor in CONTAMINANTES else "pm25"


def limpiar_archivo(nombre):
    normal = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode()
    return normal.strip().lower().replace(" ", "_")


# ---------------------------------------------------------------------------
# Autenticación y panel
# ---------------------------------------------------------------------------

def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.get_user()
        login(request, usuario)
        messages.success(request, f"Bienvenido de nuevo, {usuario.get_full_name() or usuario.username}.")
        return redirect(request.GET.get("next") or "dashboard")
    return render(request, "login.html", {"form": form})


@require_POST
@login_required
def cerrar_sesion(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard(request):
    contaminante = contaminante_valido(request.GET.get("contaminante"))
    resumen = resumen_general(contaminante)
    umbrales = umbrales_actuales()

    hoy = ahora()
    inicio_hoy = datetime.combine(hoy.date(), time.min)
    ultimas = Medicion.objects.select_related("estacion").order_by("-fecha_hora")[:8]
    for medicion in ultimas:
        medicion.niveles = {clave: clasificar(clave, getattr(medicion, clave), umbrales) for clave in CONTAMINANTES}

    meteo_reciente = Meteorologia.objects.select_related("estacion").order_by("-fecha_hora")[:5]
    meteo_prom = Meteorologia.objects.filter(fecha_hora__gte=hoy - timedelta(hours=24)).aggregate(
        temperatura=Avg("temperatura_c"), viento=Avg("viento_velocidad_ms")
    )

    serie_pm25 = serie_diaria("pm25", 14)
    serie_pm10 = serie_diaria("pm10", 14)

    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "dashboard",
            "titulo": "Panel de control",
            "contaminante_sel": contaminante,
            "meta_contaminante": CONTAMINANTES[contaminante],
            "resumen": resumen,
            "total_estaciones": Estacion.objects.count(),
            "estaciones_activas": Estacion.objects.filter(activa=True).count(),
            "mediciones_hoy": Medicion.objects.filter(fecha_hora__gte=inicio_hoy).count(),
            "total_mediciones": Medicion.objects.count(),
            "ultimas": ultimas,
            "meteo_reciente": meteo_reciente,
            "meteo_prom": meteo_prom,
            "serie": {"etiquetas": serie_pm25["etiquetas"], "pm25": serie_pm25["valores"], "pm10": serie_pm10["valores"]},
            "estaciones_json": resumen["filas"],
            "umbrales_json": {c: {"bajo": u.limite_bajo, "medio": u.limite_medio, "alto": u.limite_alto, "unidad": u.unidad} for c, u in umbrales.items()},
            "umbral_actual": umbrales.get(contaminante),
            "umbral_actual_json": {
                "bajo": umbrales[contaminante].limite_bajo,
                "medio": umbrales[contaminante].limite_medio,
                "alto": umbrales[contaminante].limite_alto,
                "unidad": umbrales[contaminante].unidad,
            } if contaminante in umbrales else {},
            "nivel_promedio": clasificar(contaminante, resumen["promedio"], umbrales),
            "zonas_count": Zona.objects.count(),
        }
    )
    return render(request, "dashboard.html", contexto)


# ---------------------------------------------------------------------------
# Estaciones
# ---------------------------------------------------------------------------

@login_required
def estaciones(request):
    qs = Estacion.objects.select_related("zona").order_by("nombre")
    busqueda = request.GET.get("q", "").strip()
    zona_id = request.GET.get("zona", "")
    estado = request.GET.get("estado", "")
    if busqueda:
        qs = qs.filter(nombre__icontains=busqueda) | qs.filter(codigo__icontains=busqueda)
    if zona_id:
        qs = qs.filter(zona_id=zona_id)
    if estado in ("activa", "inactiva"):
        qs = qs.filter(activa=estado == "activa")

    umbrales = umbrales_actuales()
    filas = []
    for estacion in qs:
        ultima = estacion.mediciones.order_by("-fecha_hora").first()
        filas.append(
            {
                "estacion": estacion,
                "ultima": ultima,
                "niveles": {
                    clave: clasificar(clave, getattr(ultima, clave), umbrales) if ultima else clasificar(clave, None)
                    for clave in CONTAMINANTES
                },
            }
        )

    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "estaciones",
            "titulo": "Estaciones de monitoreo",
            "filas": filas,
            "zonas": Zona.objects.all(),
            "filtros": {"q": busqueda, "zona": zona_id, "estado": estado},
            "estaciones_json": resumen_estaciones("pm25"),
            "umbrales_json": {
                c: {"bajo": u.limite_bajo, "medio": u.limite_medio, "alto": u.limite_alto, "unidad": u.unidad}
                for c, u in umbrales_actuales().items()
            },
            "total_estaciones": Estacion.objects.count(),
            "total_activas": Estacion.objects.filter(activa=True).count(),
            "total_alertas": sum(1 for f in filas if f["niveles"]["pm25"]["clave"] in ("alto", "critico")),
        }
    )
    return render(request, "estaciones/lista.html", contexto)


@login_required
def estacion_detalle(request, pk):
    estacion = get_object_or_404(Estacion.objects.select_related("zona"), pk=pk)
    umbrales = umbrales_actuales()
    mediciones = estacion.mediciones.order_by("-fecha_hora")[:12]
    for medicion in mediciones:
        medicion.niveles = {clave: clasificar(clave, getattr(medicion, clave), umbrales) for clave in CONTAMINANTES}
    ultima = estacion.mediciones.order_by("-fecha_hora").first()
    ultimos_valores = {}
    for clave in CONTAMINANTES:
        fila = estacion.mediciones.filter(**{f"{clave}__isnull": False}).order_by("-fecha_hora").first()
        ultimos_valores[clave] = getattr(fila, clave) if fila else None
    ultima_meteo = estacion.meteorologias.order_by("-fecha_hora").first()
    meteo = estacion.meteorologias.order_by("-fecha_hora")[:15]

    desde_30 = ahora() - timedelta(days=29)
    stats = {}
    for clave in CONTAMINANTES:
        stats[clave] = estadisticas(estacion.mediciones.filter(fecha_hora__gte=desde_30), clave)

    series = {
        clave: serie_diaria(clave, 30, estacion=estacion) for clave in ("pm25", "pm10", "no2", "o3")
    }

    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "estaciones",
            "titulo": estacion.nombre,
            "estacion": estacion,
            "ultima": ultima,
            "ultimos_valores": ultimos_valores,
            "ultima_meteo": ultima_meteo,
            "mediciones": mediciones,
            "meteo": meteo,
            "stats": stats,
            "series_json": series,
            "niveles_ultima": {clave: clasificar(clave, ultimos_valores[clave], umbrales) for clave in CONTAMINANTES},
            "mediciones_total": estacion.mediciones.count(),
            "meteo_total": estacion.meteorologias.count(),
            "estacion_json": [
                {
                    "id": estacion.id,
                    "codigo": estacion.codigo,
                    "nombre": estacion.nombre,
                    "lat": estacion.latitud,
                    "lng": estacion.longitud,
                    "elevacion": estacion.elevacion,
                    "zona": estacion.zona.nombre if estacion.zona else None,
                    "valor": ultimos_valores.get("pm25"),
                    "fecha": ultima.fecha_hora.isoformat() if ultima else None,
                    "nivel": clasificar("pm25", ultimos_valores.get("pm25"), umbrales),
                }
            ],
            "umbral_pm25_json": {
                "bajo": umbrales["pm25"].limite_bajo,
                "medio": umbrales["pm25"].limite_medio,
                "alto": umbrales["pm25"].limite_alto,
                "unidad": umbrales["pm25"].unidad,
            } if "pm25" in umbrales else {},
        }
    )
    return render(request, "estaciones/detalle.html", contexto)


@roles_permitidos()
def estacion_crear(request):
    form = EstacionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        estacion = form.save()
        messages.success(request, f"Estación {estacion.nombre} creada correctamente.")
        return redirect("estacion_detalle", pk=estacion.pk)
    contexto = contexto_base(request)
    contexto.update({"pagina": "estaciones", "titulo": "Nueva estación", "form": form, "modo": "crear"})
    return render(request, "estaciones/formulario.html", contexto)


@roles_permitidos()
def estacion_editar(request, pk):
    estacion = get_object_or_404(Estacion, pk=pk)
    form = EstacionForm(request.POST or None, instance=estacion)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Estación actualizada correctamente.")
        return redirect("estacion_detalle", pk=estacion.pk)
    contexto = contexto_base(request)
    contexto.update(
        {"pagina": "estaciones", "titulo": f"Editar {estacion.nombre}", "form": form, "modo": "editar", "estacion": estacion}
    )
    return render(request, "estaciones/formulario.html", contexto)


@require_POST
@roles_permitidos()
def estacion_estado(request, pk):
    estacion = get_object_or_404(Estacion, pk=pk)
    estacion.activa = not estacion.activa
    estacion.save(update_fields=["activa"])
    messages.success(request, f"{estacion.nombre} ahora está {'activa' if estacion.activa else 'inactiva'}.")
    return redirect("estaciones")


# ---------------------------------------------------------------------------
# Mediciones
# ---------------------------------------------------------------------------

@login_required
def mediciones(request):
    qs = Medicion.objects.select_related("estacion").order_by("-fecha_hora")
    estacion_id = request.GET.get("estacion", "")
    desde = parse_fecha(request.GET.get("desde"), None)
    hasta = parse_fecha(request.GET.get("hasta"), None)
    contaminante = request.GET.get("contaminante", "")
    if estacion_id:
        qs = qs.filter(estacion_id=estacion_id)
    if desde:
        qs = qs.filter(fecha_hora__date__gte=desde)
    if hasta:
        qs = qs.filter(fecha_hora__date__lte=hasta)
    if contaminante in CONTAMINANTES:
        qs = qs.filter(**{f"{contaminante}__isnull": False})

    umbrales = umbrales_actuales()
    paginator = Paginator(qs, 20)
    pagina = paginator.get_page(request.GET.get("page"))
    for medicion in pagina:
        medicion.niveles = {clave: clasificar(clave, getattr(medicion, clave), umbrales) for clave in CONTAMINANTES}

    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "mediciones",
            "titulo": "Registro de mediciones",
            "pagina_obj": pagina,
            "total": qs.count(),
            "estaciones": Estacion.objects.all(),
            "filtros": {
                "estacion": estacion_id,
                "desde": request.GET.get("desde", ""),
                "hasta": request.GET.get("hasta", ""),
                "contaminante": contaminante,
            },
            "querystring": querystring_sin_page(request),
        }
    )
    return render(request, "mediciones/lista.html", contexto)


@roles_permitidos("tecnico")
def medicion_crear(request):
    form = MedicionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        medicion = form.save(commit=False)
        medicion.creado_por = request.user
        medicion.save()
        messages.success(request, "Medición registrada correctamente.")
        return redirect("mediciones")
    contexto = contexto_base(request)
    contexto.update({"pagina": "mediciones", "titulo": "Nueva medición", "form": form, "modo": "crear", "umbrales": umbrales_actuales().values()})
    return render(request, "mediciones/formulario.html", contexto)


@roles_permitidos("tecnico")
def medicion_editar(request, pk):
    medicion = get_object_or_404(Medicion, pk=pk)
    form = MedicionForm(request.POST or None, instance=medicion)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Medición actualizada correctamente.")
        return redirect("mediciones")
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "mediciones",
            "titulo": "Editar medición",
            "form": form,
            "modo": "editar",
            "medicion": medicion,
            "umbrales": umbrales_actuales().values(),
        }
    )
    return render(request, "mediciones/formulario.html", contexto)


@require_POST
@roles_permitidos()
def medicion_eliminar(request, pk):
    medicion = get_object_or_404(Medicion, pk=pk)
    medicion.delete()
    messages.success(request, "Medición eliminada.")
    return redirect("mediciones")


# ---------------------------------------------------------------------------
# Meteorología
# ---------------------------------------------------------------------------

@login_required
def meteorologia(request):
    form = MeteorologiaForm()
    if request.method == "POST":
        if rol_actual(request) not in ("administrador", "tecnico"):
            messages.error(request, "No tienes permisos para registrar variables meteorológicas.")
            return redirect("meteorologia")
        form = MeteorologiaForm(request.POST)
        if form.is_valid():
            observacion = form.save(commit=False)
            observacion.creado_por = request.user
            observacion.save()
            messages.success(request, "Observación meteorológica registrada.")
            return redirect("meteorologia")

    qs = Meteorologia.objects.select_related("estacion").order_by("-fecha_hora")
    estacion_id = request.GET.get("estacion", "")
    desde = parse_fecha(request.GET.get("desde"), None)
    hasta = parse_fecha(request.GET.get("hasta"), None)
    if estacion_id:
        qs = qs.filter(estacion_id=estacion_id)
    if desde:
        qs = qs.filter(fecha_hora__date__gte=desde)
    if hasta:
        qs = qs.filter(fecha_hora__date__lte=hasta)

    paginator = Paginator(qs, 25)
    pagina = paginator.get_page(request.GET.get("page"))
    resumen_meteo = qs.aggregate(
        temperatura=Avg("temperatura_c"), viento=Avg("viento_velocidad_ms"), humedad=Avg("humedad_relativa")
    )
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "meteorologia",
            "titulo": "Variables meteorológicas",
            "form": form,
            "pagina_obj": pagina,
            "total": qs.count(),
            "estaciones": Estacion.objects.filter(activa=True),
            "filtros": {"estacion": estacion_id, "desde": request.GET.get("desde", ""), "hasta": request.GET.get("hasta", "")},
            "resumen_meteo": resumen_meteo,
            "querystring": querystring_sin_page(request),
        }
    )
    return render(request, "meteorologia.html", contexto)


# ---------------------------------------------------------------------------
# Zonas
# ---------------------------------------------------------------------------

@login_required
def zonas(request):
    lista = Zona.objects.annotate(total_estaciones=Count("estaciones")).order_by("nombre")
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "zonas",
            "titulo": "Zonas de estudio",
            "zonas": lista,
            "zonas_json": [
                {
                    "id": z.id,
                    "nombre": z.nombre,
                    "color": z.color,
                    "descripcion": z.descripcion,
                    "poligono": z.poligono,
                    "estaciones": z.total_estaciones,
                }
                for z in lista
            ],
            "estaciones_json": resumen_estaciones("pm25"),
            "umbrales_json": {
                c: {"bajo": u.limite_bajo, "medio": u.limite_medio, "alto": u.limite_alto, "unidad": u.unidad}
                for c, u in umbrales_actuales().items()
            },
        }
    )
    return render(request, "zonas/lista.html", contexto)


@roles_permitidos()
def zona_crear(request):
    form = ZonaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        zona = form.save()
        messages.success(request, f"Zona {zona.nombre} creada correctamente.")
        return redirect("zonas")
    contexto = contexto_base(request)
    contexto.update({"pagina": "zonas", "titulo": "Nueva zona de estudio", "form": form, "modo": "crear"})
    return render(request, "zonas/formulario.html", contexto)


@roles_permitidos()
def zona_editar(request, pk):
    zona = get_object_or_404(Zona, pk=pk)
    form = ZonaForm(request.POST or None, instance=zona)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Zona actualizada correctamente.")
        return redirect("zonas")
    contexto = contexto_base(request)
    contexto.update({"pagina": "zonas", "titulo": f"Editar {zona.nombre}", "form": form, "modo": "editar", "zona": zona})
    return render(request, "zonas/formulario.html", contexto)


# ---------------------------------------------------------------------------
# Mapa interactivo
# ---------------------------------------------------------------------------

@login_required
def mapa(request):
    contaminante = contaminante_valido(request.GET.get("contaminante"))
    fecha = parse_fecha(request.GET.get("fecha"), ahora().date())
    filas = resumen_estaciones(contaminante, fecha)
    valores = [f["valor"] for f in filas if f["valor"] is not None]
    umbrales = umbrales_actuales()
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "mapa",
            "titulo": "Mapa de contaminación",
            "contaminante_sel": contaminante,
            "fecha_sel": fecha,
            "filas_json": filas,
            "zonas_json": [
                {"nombre": z.nombre, "color": z.color, "poligono": z.poligono, "descripcion": z.descripcion}
                for z in Zona.objects.all()
            ],
            "stats": {
                "promedio": round(sum(valores) / len(valores), 4) if valores else None,
                "maximo": max(valores) if valores else None,
                "minimo": min(valores) if valores else None,
                "con_dato": len(valores),
            },
            "umbrales_json": {
                c: {"bajo": u.limite_bajo, "medio": u.limite_medio, "alto": u.limite_alto, "unidad": u.unidad}
                for c, u in umbrales.items()
            },
            "meta_contaminante": CONTAMINANTES[contaminante],
        }
    )
    return render(request, "mapa.html", contexto)


@login_required
def api_mapa(request):
    contaminante = contaminante_valido(request.GET.get("contaminante"))
    fecha = parse_fecha(request.GET.get("fecha"), ahora().date())
    filas = resumen_estaciones(contaminante, fecha)
    valores = [f["valor"] for f in filas if f["valor"] is not None]
    umbral = umbrales_actuales().get(contaminante)
    return JsonResponse(
        {
            "contaminante": contaminante,
            "unidad": CONTAMINANTES[contaminante]["unidad"],
            "fecha": fecha.isoformat(),
            "estaciones": filas,
            "stats": {
                "promedio": round(sum(valores) / len(valores), 4) if valores else None,
                "maximo": max(valores) if valores else None,
                "minimo": min(valores) if valores else None,
                "con_dato": len(valores),
            },
            "umbrales": {
                "bajo": umbral.limite_bajo if umbral else None,
                "medio": umbral.limite_medio if umbral else None,
                "alto": umbral.limite_alto if umbral else None,
                "unidad": umbral.unidad if umbral else "",
            },
        }
    )


# ---------------------------------------------------------------------------
# Comparación temporal
# ---------------------------------------------------------------------------

@login_required
def comparar(request):
    hoy = ahora().date()
    contaminante = contaminante_valido(request.GET.get("contaminante"))
    a_inicio = parse_fecha(request.GET.get("a_inicio"), hoy - timedelta(days=6))
    a_fin = parse_fecha(request.GET.get("a_fin"), hoy)
    b_inicio = parse_fecha(request.GET.get("b_inicio"), hoy - timedelta(days=13))
    b_fin = parse_fecha(request.GET.get("b_fin"), hoy - timedelta(days=7))
    if a_inicio > a_fin:
        a_inicio, a_fin = a_fin, a_inicio
    if b_inicio > b_fin:
        b_inicio, b_fin = b_fin, b_inicio

    filas_a = promedios_por_estacion(a_inicio, a_fin, contaminante)
    filas_b = promedios_por_estacion(b_inicio, b_fin, contaminante)
    mapa_b = {fila["id"]: fila for fila in filas_b}
    comparacion = []
    for fila in filas_a:
        anterior = mapa_b.get(fila["id"])
        comparacion.append(
            {
                **fila,
                "anterior": anterior["promedio"] if anterior else None,
                "variacion": variacion(fila["promedio"], anterior["promedio"] if anterior else None),
            }
        )

    qs_a = Medicion.objects.filter(fecha_hora__date__gte=a_inicio, fecha_hora__date__lte=a_fin, **{f"{contaminante}__isnull": False})
    qs_b = Medicion.objects.filter(fecha_hora__date__gte=b_inicio, fecha_hora__date__lte=b_fin, **{f"{contaminante}__isnull": False})
    stats_a = estadisticas(qs_a, contaminante)
    stats_b = estadisticas(qs_b, contaminante)

    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "comparar",
            "titulo": "Comparación temporal",
            "contaminante_sel": contaminante,
            "meta_contaminante": CONTAMINANTES[contaminante],
            "periodo_a": {"inicio": a_inicio, "fin": a_fin, "stats": stats_a},
            "periodo_b": {"inicio": b_inicio, "fin": b_fin, "stats": stats_b},
            "comparacion": comparacion,
            "variacion_global": variacion(stats_a["promedio"], stats_b["promedio"]),
            "etiquetas_json": [fila["codigo"] for fila in comparacion],
            "valores_a_json": [fila["promedio"] for fila in comparacion],
            "valores_b_json": [fila["anterior"] for fila in comparacion],
        }
    )
    return render(request, "comparar.html", contexto)


# ---------------------------------------------------------------------------
# Reportes
# ---------------------------------------------------------------------------

def _datos_reporte(request):
    hoy = ahora().date()
    tipo = request.GET.get("tipo", "contaminante")
    contaminante = contaminante_valido(request.GET.get("contaminante"))
    desde = parse_fecha(request.GET.get("desde"), hoy - timedelta(days=29))
    hasta = parse_fecha(request.GET.get("hasta"), hoy)
    if desde > hasta:
        desde, hasta = hasta, desde
    estacion = None
    estacion_id = request.GET.get("estacion", "")
    if estacion_id:
        estacion = Estacion.objects.filter(pk=estacion_id).first()
    if estacion is None:
        estacion = Estacion.objects.order_by("nombre").first()

    qs = Medicion.objects.select_related("estacion").filter(fecha_hora__date__gte=desde, fecha_hora__date__lte=hasta)
    if tipo == "estacion" and estacion:
        qs = qs.filter(estacion=estacion)
    if tipo == "contaminante":
        qs = qs.filter(**{f"{contaminante}__isnull": False})

    stats = estadisticas(qs, contaminante)
    distribucion = distribucion_niveles(qs, contaminante)
    filas_diarias = (
        qs.annotate(dia=TruncDate("fecha_hora"))
        .values("dia")
        .annotate(
            promedio=Avg(contaminante),
            minimo=Min(contaminante),
            maximo=Max(contaminante),
            registros=Count(contaminante),
        )
        .order_by("dia")
    )
    filas_diarias = [
        {
            "dia": fila["dia"],
            "promedio": round(fila["promedio"], 4),
            "minimo": round(fila["minimo"], 4),
            "maximo": round(fila["maximo"], 4),
            "registros": fila["registros"],
        }
        for fila in filas_diarias
    ]
    por_estacion = promedios_por_estacion(desde, hasta, contaminante) if tipo == "contaminante" else []
    umbrales = umbrales_actuales()
    for fila in filas_diarias:
        fila["nivel"] = clasificar(contaminante, fila["promedio"], umbrales)
    for fila in por_estacion:
        fila["nivel"] = clasificar(contaminante, fila["promedio"], umbrales)
    return {
        "tipo": tipo,
        "contaminante": contaminante,
        "desde": desde,
        "hasta": hasta,
        "estacion": estacion,
        "stats": stats,
        "nivel_promedio": clasificar(contaminante, stats["promedio"], umbrales),
        "distribucion": distribucion,
        "filas_diarias": filas_diarias,
        "por_estacion": por_estacion,
    }


@login_required
def reportes(request):
    datos = _datos_reporte(request)
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "reportes",
            "titulo": "Generación de reportes",
            "meta_contaminante": CONTAMINANTES[datos["contaminante"]],
            "estaciones": Estacion.objects.all(),
            **datos,
            "generado": ahora(),
            "querystring": request.GET.urlencode(),
        }
    )
    return render(request, "reportes.html", contexto)


@login_required
def reporte_csv(request):
    datos = _datos_reporte(request)
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = (
        f'attachment; filename="reporte_{datos["contaminante"]}_{datos["desde"]}_{datos["hasta"]}.csv"'
    )
    respuesta.write("\ufeff")
    escritor = csv.writer(respuesta)
    escritor.writerow(["Reporte de calidad del aire"])
    escritor.writerow(["Contaminante", CONTAMINANTES[datos["contaminante"]]["nombre"]])
    escritor.writerow(["Desde", datos["desde"], "Hasta", datos["hasta"]])
    escritor.writerow([])
    if datos["tipo"] == "contaminante":
        escritor.writerow(["Estación", "Código", "Promedio", "Registros"])
        for fila in datos["por_estacion"]:
            escritor.writerow([fila["nombre"], fila["codigo"], fila["promedio"], fila["registros"]])
    escritor.writerow([])
    escritor.writerow(["Fecha", "Promedio", "Mínimo", "Máximo", "Registros"])
    for fila in datos["filas_diarias"]:
        escritor.writerow([fila["dia"], fila["promedio"], fila["minimo"], fila["maximo"], fila["registros"]])
    return respuesta


# ---------------------------------------------------------------------------
# Modelo 3D
# ---------------------------------------------------------------------------

@login_required
def modelo_3d(request):
    estaciones = list(Estacion.objects.filter(activa=True).values("id", "codigo", "nombre", "latitud", "longitud", "elevacion"))
    resumen = {fila["id"]: fila for fila in resumen_estaciones("pm25")}
    for estacion in estaciones:
        dato = resumen.get(estacion["id"])
        estacion["pm25"] = dato["valor"] if dato else None
        estacion["nivel"] = dato["nivel"] if dato else clasificar("pm25", None)
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "modelo3d",
            "titulo": "Modelo 3D del terreno",
            "estaciones_json": estaciones,
            "total_estaciones": len(estaciones),
            "meta_contaminante": CONTAMINANTES["pm25"],
            "umbrales_json": {
                c: {"bajo": u.limite_bajo, "medio": u.limite_medio, "alto": u.limite_alto, "unidad": u.unidad}
                for c, u in umbrales_actuales().items()
            },
        }
    )
    return render(request, "modelo3d.html", contexto)


# ---------------------------------------------------------------------------
# Importación de datos
# ---------------------------------------------------------------------------

def _leer_filas(archivo):
    nombre = archivo.name.lower()
    if nombre.endswith(".csv"):
        contenido = archivo.read()
        try:
            texto = contenido.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = contenido.decode("latin-1")
        primera = texto.splitlines()[0] if texto.splitlines() else ""
        delimitador = ";" if primera.count(";") > primera.count(",") else ","
        lector = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
        filas = []
        for fila in lector:
            filas.append({limpiar_archivo(k): v for k, v in fila.items() if k})
        return filas
    if nombre.endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook

        libro = load_workbook(archivo, read_only=True, data_only=True)
        hoja = libro.active
        iterador = hoja.iter_rows(values_only=True)
        encabezados = next(iterador, None)
        if not encabezados:
            return []
        claves = [limpiar_archivo(c) if c is not None else "" for c in encabezados]
        filas = []
        for valores in iterador:
            if all(v is None for v in valores):
                continue
            filas.append({claves[i]: valores[i] for i in range(min(len(claves), len(valores))) if claves[i]})
        return filas
    raise ValueError("Formato no soportado. Usa un archivo CSV o Excel (.xlsx).")


def _numero(valor):
    if valor is None or valor == "":
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip().replace(" ", "")
    if "," in texto and "." not in texto:
        texto = texto.replace(",", ".")
    elif "," in texto and "." in texto:
        texto = texto.replace(",", "")
    return float(texto)


def _fecha_hora(valor):
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, date):
        return datetime.combine(valor, time.min)
    texto = str(valor).strip().replace("T", " ")
    for formato in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    raise ValueError(f"fecha inválida: {valor}")


def _importar_estaciones(archivo):
    filas = _leer_filas(archivo)
    creadas = actualizadas = 0
    errores = []
    with transaction.atomic():
        for numero, fila in enumerate(filas, start=2):
            try:
                codigo = str(fila.get("codigo") or "").strip()
                nombre = str(fila.get("nombre") or "").strip()
                if not codigo or not nombre:
                    raise ValueError("código y nombre son obligatorios")
                latitud = _numero(fila.get("latitud"))
                longitud = _numero(fila.get("longitud"))
                elevacion = _numero(fila.get("elevacion"))
                if None in (latitud, longitud, elevacion):
                    raise ValueError("latitud, longitud y elevación son obligatorios")
                if not (-90 <= latitud <= 90 and -180 <= longitud <= 180):
                    raise ValueError("coordenadas fuera de rango")
                zona = None
                nombre_zona = str(fila.get("zona") or "").strip()
                if nombre_zona:
                    zona, _ = Zona.objects.get_or_create(nombre=nombre_zona, defaults={"color": "#0d9488"})
                activa_texto = str(fila.get("activa") or "si").strip().lower()
                activa = activa_texto not in ("no", "0", "false", "inactiva")
                _, creado = Estacion.objects.update_or_create(
                    codigo=codigo,
                    defaults={
                        "nombre": nombre,
                        "descripcion": str(fila.get("descripcion") or "").strip(),
                        "latitud": latitud,
                        "longitud": longitud,
                        "elevacion": elevacion,
                        "zona": zona,
                        "activa": activa,
                    },
                )
                creadas += int(creado)
                actualizadas += int(not creado)
            except Exception as exc:  # noqa: BLE001
                errores.append(f"Fila {numero}: {exc}")
    return creadas, actualizadas, errores


def _importar_mediciones(archivo):
    filas = _leer_filas(archivo)
    estaciones = {e.codigo.strip().lower(): e for e in Estacion.objects.all()}
    estaciones.update({e.nombre.strip().lower(): e for e in Estacion.objects.all()})
    nuevas = []
    errores = []
    for numero, fila in enumerate(filas, start=2):
        try:
            clave = str(fila.get("estacion") or "").strip().lower()
            estacion = estaciones.get(clave)
            if estacion is None:
                raise ValueError(f"estación no encontrada: {fila.get('estacion')}")
            fecha_hora = _fecha_hora(fila.get("fecha_hora"))
            valores = {}
            for contaminante in CONTAMINANTES:
                valor = _numero(fila.get(contaminante))
                if valor is not None:
                    if valor < 0:
                        raise ValueError(f"{contaminante} no puede ser negativo")
                    valores[contaminante] = valor
            if not valores:
                raise ValueError("no contiene valores de contaminantes")
            nuevas.append(Medicion(estacion=estacion, fecha_hora=fecha_hora, **valores))
        except Exception as exc:  # noqa: BLE001
            errores.append(f"Fila {numero}: {exc}")
    if nuevas:
        Medicion.objects.bulk_create(nuevas)
    return len(nuevas), errores


@roles_permitidos("tecnico")
def importar(request):
    resultado = None
    if request.method == "POST":
        tipo = request.POST.get("tipo")
        archivo = request.FILES.get("archivo")
        if tipo not in ("estaciones", "mediciones"):
            messages.error(request, "Selecciona el tipo de importación.")
        elif archivo is None:
            messages.error(request, "Adjunta un archivo CSV o Excel.")
        elif archivo.size > 8 * 1024 * 1024:
            messages.error(request, "El archivo supera el límite de 8 MB.")
        else:
            try:
                if tipo == "estaciones":
                    if rol_actual(request) != "administrador":
                        messages.error(request, "Solo el administrador puede importar estaciones.")
                        return redirect("importar")
                    creadas, actualizadas, errores = _importar_estaciones(archivo)
                    resultado = {
                        "tipo": "estaciones",
                        "creadas": creadas,
                        "actualizadas": actualizadas,
                        "errores": errores,
                        "total": creadas + actualizadas,
                    }
                else:
                    nuevas, errores = _importar_mediciones(archivo)
                    resultado = {"tipo": "mediciones", "nuevas": nuevas, "errores": errores, "total": nuevas}
                if resultado["total"]:
                    messages.success(request, f"Importación completada: {resultado['total']} registros procesados.")
                else:
                    messages.warning(request, "No se importó ningún registro. Revisa los errores.")
            except Exception as exc:  # noqa: BLE001
                messages.error(request, f"No se pudo leer el archivo: {exc}")

    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "importar",
            "titulo": "Importar datos",
            "resultado": resultado,
            "total_estaciones": Estacion.objects.count(),
            "total_mediciones": Medicion.objects.count(),
        }
    )
    return render(request, "importar.html", contexto)


@login_required
def muestra_csv(request, tipo):
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = f'attachment; filename="muestra_{tipo}.csv"'
    respuesta.write("\ufeff")
    if tipo == "estaciones":
        respuesta.write("codigo,nombre,descripcion,latitud,longitud,elevacion,zona,activa\n")
        respuesta.write("EST-101,Estación Ejemplo,Estación de demostración,4.6486,-74.0620,2620,Zona Centro,si\n")
    else:
        respuesta.write("estacion,fecha_hora,pm25,pm10,no2,so2,co,o3\n")
        respuesta.write("EST-001,2026-01-15 08:00,28.4,46.2,0.031,0.009,1.2,0.025\n")
    return respuesta


# ---------------------------------------------------------------------------
# Administración: usuarios y umbrales
# ---------------------------------------------------------------------------

@roles_permitidos()
def usuarios(request):
    lista = User.objects.select_related("perfil").order_by("username")
    contexto = contexto_base(request)
    contexto.update(
        {
            "pagina": "usuarios",
            "titulo": "Gestión de usuarios",
            "usuarios": lista,
            "total_admins": sum(1 for u in lista if getattr(getattr(u, "perfil", None), "rol", "") == "administrador" or u.is_superuser),
            "total_activos": sum(1 for u in lista if u.is_active),
        }
    )
    return render(request, "usuarios/lista.html", contexto)


@roles_permitidos()
def usuario_crear(request):
    form = UsuarioCrearForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        messages.success(request, f"Usuario {usuario.username} creado correctamente.")
        return redirect("usuarios")
    contexto = contexto_base(request)
    contexto.update({"pagina": "usuarios", "titulo": "Nuevo usuario", "form": form})
    return render(request, "usuarios/formulario.html", contexto)


@roles_permitidos()
def usuario_editar(request, pk):
    usuario = get_object_or_404(User.objects.select_related("perfil"), pk=pk)
    form = UsuarioEditarForm(request.POST or None, instance=usuario)
    if request.method == "POST" and form.is_valid():
        if usuario == request.user:
            if not form.cleaned_data["is_active"]:
                messages.error(request, "No puedes desactivar tu propia cuenta.")
                return redirect("usuario_editar", pk=pk)
            if form.cleaned_data["rol"] != "administrador":
                messages.error(request, "No puedes quitarte el rol de administrador.")
                return redirect("usuario_editar", pk=pk)
        form.save()
        messages.success(request, "Usuario actualizado correctamente.")
        return redirect("usuarios")
    contexto = contexto_base(request)
    contexto.update({"pagina": "usuarios", "titulo": f"Editar {usuario.username}", "form": form, "usuario_editado": usuario})
    return render(request, "usuarios/formulario.html", contexto)


@require_POST
@roles_permitidos()
def usuario_estado(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    if usuario == request.user:
        messages.error(request, "No puedes desactivar tu propia cuenta.")
    else:
        usuario.is_active = not usuario.is_active
        usuario.save(update_fields=["is_active"])
        messages.success(request, f"Usuario {usuario.username} {'activado' if usuario.is_active else 'desactivado'}.")
    return redirect("usuarios")


@roles_permitidos()
def umbrales(request):
    FormSet = modelformset_factory(Umbral, form=UmbralForm, extra=0, can_delete=False)
    formset = FormSet(request.POST or None, queryset=Umbral.objects.all())
    if request.method == "POST" and formset.is_valid():
        formset.save()
        messages.success(request, "Umbrales actualizados. Los mapas y alertas ya reflejan los cambios.")
        return redirect("umbrales")
    filas = []
    for form in formset:
        meta = CONTAMINANTES.get(form.instance.contaminante, {})
        filas.append({"form": form, "meta": meta, "umbral": form.instance})
    contexto = contexto_base(request)
    contexto.update({"pagina": "umbrales", "titulo": "Umbrales de calidad del aire", "formset": formset, "filas": filas})
    return render(request, "umbrales.html", contexto)
