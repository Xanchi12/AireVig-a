from django.contrib import admin
from django.urls import path

from monitoreo import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard, name="dashboard"),
    path("login/", views.iniciar_sesion, name="login"),
    path("salir/", views.cerrar_sesion, name="logout"),
    path("estaciones/", views.estaciones, name="estaciones"),
    path("estaciones/nueva/", views.estacion_crear, name="estacion_crear"),
    path("estaciones/<int:pk>/", views.estacion_detalle, name="estacion_detalle"),
    path("estaciones/<int:pk>/editar/", views.estacion_editar, name="estacion_editar"),
    path("estaciones/<int:pk>/estado/", views.estacion_estado, name="estacion_estado"),
    path("mediciones/", views.mediciones, name="mediciones"),
    path("mediciones/nueva/", views.medicion_crear, name="medicion_crear"),
    path("mediciones/<int:pk>/editar/", views.medicion_editar, name="medicion_editar"),
    path("mediciones/<int:pk>/eliminar/", views.medicion_eliminar, name="medicion_eliminar"),
    path("meteorologia/", views.meteorologia, name="meteorologia"),
    path("zonas/", views.zonas, name="zonas"),
    path("zonas/nueva/", views.zona_crear, name="zona_crear"),
    path("zonas/<int:pk>/editar/", views.zona_editar, name="zona_editar"),
    path("mapa/", views.mapa, name="mapa"),
    path("api/mapa/", views.api_mapa, name="api_mapa"),
    path("comparar/", views.comparar, name="comparar"),
    path("reportes/", views.reportes, name="reportes"),
    path("reportes/csv/", views.reporte_csv, name="reporte_csv"),
    path("modelo-3d/", views.modelo_3d, name="modelo_3d"),
    path("importar/", views.importar, name="importar"),
    path("importar/muestra/<str:tipo>/", views.muestra_csv, name="muestra_csv"),
    path("administracion/usuarios/", views.usuarios, name="usuarios"),
    path("administracion/usuarios/nuevo/", views.usuario_crear, name="usuario_crear"),
    path("administracion/usuarios/<int:pk>/editar/", views.usuario_editar, name="usuario_editar"),
    path("administracion/usuarios/<int:pk>/estado/", views.usuario_estado, name="usuario_estado"),
    path("administracion/umbrales/", views.umbrales, name="umbrales"),
]

admin.site.site_header = "Monitor de Calidad del Aire"
admin.site.site_title = "Monitor de Calidad del Aire"
admin.site.index_title = "Administración"
