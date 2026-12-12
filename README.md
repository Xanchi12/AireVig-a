# AireVigía · Sistema de monitoreo de contaminación del aire

Aplicación web desarrollada en **Python + Django** para registrar, analizar y visualizar la calidad del aire de una ciudad. Incluye datos de demostración de **Bogotá D.C.**, mapas de interpolación, comparación temporal, reportes y un modelo 3D del terreno.

> Proyecto académico. Los datos incluidos son simulados y no representan mediciones oficiales.

---

## 1. Funcionalidades

- **Panel de control** con promedio del contaminante seleccionado, estaciones activas, alertas, últimas mediciones, meteorología y tendencia de 14 días.
- **Estaciones de monitoreo**: CRUD, ubicación geográfica, elevación, zona y estado activo/inactivo.
- **Mediciones**: registro y edición de PM2.5, PM10, NO₂, SO₂, CO y O₃, con filtros por estación, fecha y contaminante.
- **Meteorología**: temperatura, velocidad y dirección del viento, humedad relativa e historial filtrable.
- **Mapa de contaminación**: interpolación **IDW** calculada en el navegador, capa de calor, estaciones, zonas y leyenda por umbrales.
- **Zonas de estudio**: delimitación de polígonos con Leaflet.draw y asociación de estaciones.
- **Comparación temporal**: dos periodos, promedios por estación, variación porcentual y gráfico comparativo.
- **Reportes**: reporte por contaminante o por estación, distribución por niveles, detalle diario, exportación CSV e impresión/PDF del navegador.
- **Modelo 3D**: relieve interpolado a partir de las elevaciones de las estaciones, coloreado por elevación o por PM2.5, con exageración vertical y estaciones interactivas.
- **Importación CSV/Excel** de estaciones y mediciones, con validación fila a fila y reporte de errores.
- **Usuarios y roles**: administrador, técnico ambiental, analista ambiental y usuario de consulta.
- **Umbrales configurables** para clasificar cada medición en bajo, moderado, alto o crítico.

### Cobertura de los requisitos del proyecto

| Requisito | Implementación |
|---|---|
| RF-01 · Información geográfica | Zonas con polígonos, estaciones georreferenciadas y mapas base. |
| RF-02 · Visualización geoespacial | Mapa 2D con IDW/calor y modelo 3D del terreno (DEM demostrativo). |
| RF-03 · Registro de contaminantes | PM2.5, PM10, NO₂, SO₂, CO y O₃ con unidades y validación. |
| RF-04 · Meteorología | Temperatura, viento (velocidad y dirección) y humedad relativa. |
| RF-05 · Mapas de contaminación | Interpolación IDW y capa de calor por contaminante y fecha. |
| RF-06 · Zonas críticas | Clasificación por umbrales, alertas y estaciones en nivel alto/crítico. |
| RF-07 · Comparación temporal | Comparación de dos periodos con variación por estación. |
| RF-08 · Reportes | Reporte imprimible/PDF y exportación CSV. |
| RF-09 · Usuarios y roles | Autenticación y permisos diferenciados por rol. |
| RF-10 · Configuración | Umbrales editables que alimentan mapas, alertas y reportes. |

---

## 2. Tecnologías

- **Python 3.12+**
- **Django 6.1**
- **SQLite** (base de datos local, sin instalación adicional)
- **openpyxl** para importar archivos Excel
- **Leaflet** + **Leaflet.draw** para mapas 2D
- **Chart.js** para gráficas
- **Three.js** para el modelo 3D
- HTML, CSS y JavaScript sin frameworks de frontend

Las librerías de mapas, gráficas y 3D están incluidas en `static/vendor/`, por lo que no dependen de CDN. Los mosaicos del mapa se cargan desde OpenStreetMap y requieren conexión a internet.

---

## 3. Instalación y ejecución

### Opción rápida (Windows)

1. Abre la carpeta del proyecto.
2. Haz doble clic en **`iniciar.bat`**.
3. El script crea el entorno virtual si no existe, instala dependencias, aplica migraciones, carga los datos demo si la base está vacía y abre el navegador en `http://127.0.0.1:8000`.

### Opción manual

```powershell
cd C:\Users\braul\monitor_aire
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Abre `http://127.0.0.1:8000` en el navegador.

### Regenerar los datos de demostración

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo
```

El comando es idempotente: recrea zonas, estaciones, umbrales y usuarios, y reemplaza las mediciones y observaciones meteorológicas por 45 días de datos simulados.

---

## 4. Usuarios de demostración

| Usuario | Contraseña | Rol | Permisos principales |
|---|---|---|---|
| `admin` | `admin123` | Administrador | Acceso completo, usuarios, estaciones, zonas y umbrales. |
| `tecnico` | `tecnico123` | Técnico ambiental | Registra mediciones, meteorología e importa datos. |
| `analista` | `analista123` | Analista ambiental | Consulta mapas, comparaciones y reportes. |
| `consulta` | `consulta123` | Usuario de consulta | Visualiza panel, mapas y reportes. |

En la pantalla de inicio de sesión hay botones que rellenan automáticamente las credenciales.

---

## 5. Estructura del proyecto

```text
monitor_aire/
├── config/                  # Configuración de Django y rutas principales
├── monitoreo/
│   ├── management/commands/ # Comando seed_demo
│   ├── migrations/          # Migraciones de la base de datos
│   ├── templatetags/        # Filtros e iconos para plantillas
│   ├── admin.py             # Administración de Django
│   ├── constants.py         # Contaminantes, niveles y roles
│   ├── forms.py             # Formularios y validaciones
│   ├── models.py            # Perfil, Zona, Estación, Medición, Meteorología, Umbral
│   ├── services.py          # Clasificación, estadísticas, series y resúmenes
│   └── views.py             # Vistas, permisos, importación y API del mapa
├── templates/               # Plantillas HTML
├── static/
│   ├── css/app.css          # Estilos
│   ├── js/app.js            # Utilidades de mapas y formato
│   └── vendor/              # Leaflet, Chart.js, Three.js, Leaflet.draw
├── db.sqlite3               # Base de datos con datos demo
├── iniciar.bat              # Lanzador para Windows
├── manage.py
└── requirements.txt
```

---

## 6. Modelo de datos

- **Perfil**: extiende al usuario de Django con un rol.
- **Zona**: nombre, color, descripción y polígono geográfico.
- **Estación**: código, nombre, coordenadas, elevación, zona y estado.
- **Medición**: estación, fecha/hora y concentraciones de seis contaminantes.
- **Meteorología**: estación, fecha/hora, temperatura, viento y humedad.
- **Umbral**: límites bajo, moderado y alto por contaminante.

La clasificación de niveles se calcula en `services.py` y se reutiliza en el panel, las estaciones, el mapa, la comparación y los reportes.

---

## 7. Notas y limitaciones

- **Mapas**: los mosaicos se obtienen de OpenStreetMap; sin internet el mapa base no se muestra, pero las capas de estaciones, zonas e interpolación siguen funcionando.
- **Modelo 3D**: es un **DEM demostrativo** generado por interpolación de las elevaciones de las estaciones. No carga un modelo digital de elevación real; el código está preparado para reemplazarlo por uno de mayor resolución.
- **PDF**: la exportación se realiza con la función de impresión del navegador (“Guardar como PDF”). El CSV sí se genera directamente en el servidor.
- **Datos**: las mediciones son simuladas con patrones horarios, episodios de contaminación y pérdidas ocasionales de datos.
- **Producción**: la configuración actual es de desarrollo (`DEBUG=True`, SQLite). Para despliegue se recomienda PostgreSQL, `DEBUG=False`, variables de entorno y un servidor WSGI/ASGI.

---

## 8. Comandos útiles

```powershell
# Verificar configuración del proyecto
.\.venv\Scripts\python.exe manage.py check

# Aplicar migraciones
.\.venv\Scripts\python.exe manage.py migrate

# Crear un administrador adicional
.\.venv\Scripts\python.exe manage.py createsuperuser

# Abrir la administración de Django
# http://127.0.0.1:8000/admin/
```

---

**AireVigía** · Proyecto académico de monitoreo ambiental · 2026
