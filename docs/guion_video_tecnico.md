# Guion · Video técnico

**Proyecto:** AireVigía · Sistema de monitoreo de contaminación del aire
**Duración objetivo:** 18:30 (rango permitido: 15–20 min)
**Idioma:** español
**Público:** docente evaluador y compañeros con conocimientos de programación
**Formato:** narración + pantalla + fragmentos de código
**Dirección vigente:** `http://34.207.236.174` (HTTP sobre IP pública de AWS Academy)

> **Antes de grabar:** confirma que la instancia esté en `Running` y que `http://34.207.236.174/login/` responda. Ten abierta esa URL, una terminal SSH a la instancia y el proyecto en el editor (VS Code). Cierra notificaciones y usa zoom de editor 16–18 px.

**Convenciones del guion:**
- 🎙️ Narración.
- 🖥️ Acción en pantalla.
- 📄 Archivo a mostrar.
- 🔤 Texto en pantalla.

---

## 0. Introducción · 0:00–0:35

🎙️ En este video presento el diseño técnico y la implementación de AireVigía, un sistema web para monitorear la calidad del aire. Voy a mostrar la arquitectura, el modelo de datos, la lógica de negocio, los módulos principales, las decisiones de seguridad y el despliegue en AWS. Al final explico las limitaciones y el trabajo futuro.

🖥️ Dashboard en pantalla completa. Movimiento lento del mouse por las tarjetas.

🔤 *Diseño técnico e implementación · AireVigía*

---

## 1. Problema, alcance y requisitos · 0:35–2:00

🎙️ El problema es concreto: las mediciones de calidad del aire suelen estar dispersas en hojas de cálculo, sin contexto geográfico ni comparación temporal. AireVigía centraliza estaciones, contaminantes y meteorología, y los convierte en mapas, alertas y reportes.

🎙️ El alcance está definido por diez requisitos funcionales. RF-01, información geográfica: zonas con polígonos y estaciones georreferenciadas. RF-02, visualización geoespacial: mapa 2D y modelo 3D. RF-03, registro de contaminantes: PM2.5, PM10, NO₂, SO₂, CO y O₃. RF-04, meteorología: temperatura, viento y humedad. RF-05, mapas de contaminación con interpolación IDW y capa de calor.

🎙️ RF-06, zonas críticas: clasificación por umbrales y alertas. RF-07, comparación temporal entre dos periodos. RF-08, reportes imprimibles y exportación CSV. RF-09, usuarios y roles. Y RF-10, configuración de umbrales que alimenta mapas, alertas y reportes.

🖥️ Abrir `README.md` y mostrar la tabla de cobertura. Luego volver al dashboard y señalar el selector de contaminante y las alertas.

📄 `README.md` (sección “Cobertura de los requisitos”)

🔤 *RF-01 a RF-10 · trazabilidad en el README*

---

## 2. Arquitectura y stack · 2:00–3:25

🎙️ La aplicación sigue el patrón Modelo–Plantilla–Vista de Django. El navegador pide una URL; Nginx sirve los archivos estáticos y envía el resto a Gunicorn; Gunicorn ejecuta Django, que consulta SQLite y renderiza la plantilla. La respuesta vuelve por el mismo camino.

🎙️ En producción corre sobre una instancia EC2 con Ubuntu, en AWS Academy. Nginx actúa como proxy inverso y sirve `staticfiles`. Gunicorn corre con dos workers y se administra con systemd, así que se reinicia solo si falla. La base de datos es SQLite, suficiente para el volumen del proyecto. La aplicación se publica por HTTP en la IP pública `34.207.236.174`; el laboratorio no incluye dominio ni certificado, y esa decisión se explica en la sección de despliegue.

🎙️ En el cliente uso Leaflet para mapas, Chart.js para gráficas y Three.js para el 3D. Todas las librerías están vendorizadas en `static/vendor`, así que no dependen de CDN. La única dependencia externa son las teselas de OpenStreetMap, con respaldo automático a Esri.

🖥️ Mostrar diagrama simple en pantalla (puede ser una diapositiva):

```text
Navegador → Nginx → Gunicorn → Django → SQLite
                 ↘ staticfiles
```

🖥️ Terminal: `systemctl status monitor-aire nginx --no-pager`.

📄 `config/settings.py`, `deploy/instalar_servidor.sh`

🔤 *MVT · Nginx + Gunicorn + SQLite · HTTP sobre IP pública*

---

## 3. Modelo de datos · 3:25–5:15

🎙️ El modelo tiene seis entidades. `Perfil` extiende el usuario de Django con un rol, un teléfono y se crea automáticamente con señal. `Zona` guarda nombre, color, descripción y un polígono como lista de coordenadas en un campo JSON. `Estacion` tiene código único, nombre, coordenadas, elevación, zona y estado activo.

🎙️ `Medicion` es el núcleo: estación, fecha y hora, y las concentraciones de los seis contaminantes, todas opcionales y no negativas. `Meteorologia` registra temperatura, velocidad y dirección del viento, y humedad relativa. `Umbral` define, por contaminante, los límites bajo, moderado y alto.

🎙️ Las relaciones son uno a muchos: una zona agrupa estaciones; una estación acumula mediciones y observaciones. `fecha_hora` tiene índice para acelerar los filtros por periodo. Las consultas se ordenan por fecha descendente, y las estaciones y zonas por nombre.

🖥️ Abrir `monitoreo/models.py` y recorrer las clases. Señalar `JSONField`, `db_index` y las validaciones `MinValueValidator`.

📄 `monitoreo/models.py`

🔤 *6 entidades · Perfil extiende User · polígonos en JSON*

---

## 4. Estructura del código y permisos · 5:15–6:40

🎙️ El proyecto separa configuración y aplicación. `config` contiene settings y rutas; `monitoreo` contiene modelos, formularios, vistas, servicios, constantes, plantillas de administración y el comando de datos demo. Las plantillas HTML viven en `templates` y los recursos en `static`.

🎙️ Los permisos se resuelven con el decorador `roles_permitidos`. Si el usuario es superusuario, se trata como administrador. Si su rol no está en la lista permitida, se muestra un mensaje y se redirige al panel. Sin argumentos, el decorador exige administrador; con `tecnico`, habilita a administrador y técnico. Así, las vistas de creación y edición quedan protegidas de forma declarativa.

🎙️ El contexto base expone el rol actual, si puede editar, si es administrador, los metadatos de contaminantes y la información de roles. Eso permite que la interfaz oculte acciones no permitidas, aunque la validación real siempre ocurre en el servidor.

🖥️ Abrir `monitoreo/views.py` (líneas 54–90) y `monitoreo/constants.py`. Luego entrar como `consulta/consulta123` e intentar abrir `/mediciones/nueva/`: debe redirigir con mensaje.

📄 `monitoreo/views.py`, `monitoreo/constants.py`

🔤 *4 roles · permisos declarativos · validación en servidor*

---

## 5. Panel y capa de servicios · 6:40–8:05

🎙️ La lógica de cálculo no está en las vistas: está centralizada en `services.py`. `umbrales_actuales` carga los límites; `clasificar` convierte un valor en bajo, moderado, alto o crítico; `resumen_estaciones` obtiene la última medición válida por estación; `estadisticas` calcula promedio, mínimo, máximo y número de registros.

🎙️ `distribucion_niveles` cuenta cuántas mediciones caen en cada nivel; `serie_diaria` construye la tendencia de los últimos días; `promedios_por_estacion` alimenta la comparación; `variacion` calcula el cambio porcentual; y `resumen_general` arma el contexto del panel.

🎙️ Esa separación es la decisión de diseño más importante: el mismo cálculo de umbrales se reutiliza en el panel, el mapa, las estaciones, la comparación y los reportes. Si cambia un límite, cambia todo el sistema de forma consistente.

🖥️ Mostrar `services.py` y luego el dashboard. Cambiar PM2.5 por PM10 y señalar cómo se recalculan promedio y niveles.

📄 `monitoreo/services.py`

🔤 *Una sola fuente de verdad para los cálculos*

---

## 6. CRUD, formularios y validaciones · 8:05–10:00

🎙️ Las estaciones tienen creación, edición, detalle y cambio de estado. El formulario valida rangos de latitud y longitud, elevación y unicidad del código. La ficha de estación muestra historial, promedios y últimas mediciones.

🎙️ Las mediciones se registran y editan con permisos de técnico. El formulario valida que los valores sean no negativos y que la fecha sea coherente; el listado permite filtrar por estación, contaminante y rango de fechas, con paginación. La eliminación pide confirmación y también exige permisos.

🎙️ Meteorología sigue el mismo patrón: registro, edición y filtros por estación y fecha. La dirección del viento se guarda en grados y la velocidad en metros por segundo, con validaciones de rango.

🖥️ Mostrar `monitoreo/forms.py`, crear una medición, provocar un error de validación y luego filtrar el listado. Abrir meteorología y aplicar un filtro.

📄 `monitoreo/forms.py`, `templates/mediciones.html`

🔤 *Validación en servidor · filtros y paginación*

---

## 7. Mapa e interpolación IDW · 10:00–11:55

🎙️ El mapa es el módulo con más lógica de cliente. La vista `mapa` entrega estaciones, zonas y umbrales; la API `api_mapa` devuelve, para un contaminante y una fecha, el último valor válido por estación. El navegador pinta la superficie con interpolación por distancia inversa al cuadrado: cada píxel pondera las estaciones cercanas y divide por la suma de pesos. Para corregir la distorsión de la longitud según la latitud, se aplica un factor al eje horizontal.

🎙️ El resultado se dibuja en un canvas y se superpone al mapa con `L.imageOverlay`. La capa de calor usa el mismo cálculo con un degradado. Los colores salen de los umbrales: verde, amarillo, naranja y rojo. Las estaciones y zonas se dibujan como capas independientes y se pueden ocultar.

🎙️ Un detalle importante: OpenStreetMap exige que la petición incluya un Referer. Django, por defecto, envía `Referrer-Policy: same-origin`, lo que elimina esa cabecera en peticiones externas y provoca un 403 en las teselas. La solución fue configurar `strict-origin-when-cross-origin` y fijar `referrerPolicy` en Leaflet. Además, si OSM falla, el mapa cambia automáticamente a Esri y muestra un aviso.

🖥️ Abrir `views.py` (`api_mapa`), luego `templates/mapa.html` en la sección del canvas IDW y `static/js/app.js` en la creación de capas. En vivo: alternar IDW y calor, cambiar fecha, hacer zoom y abrir el tooltip de una estación.

📄 `monitoreo/views.py`, `templates/mapa.html`, `static/js/app.js`

🔤 *IDW en el navegador · pesos 1/d² · respaldo Esri*

---

## 8. Zonas de estudio · 11:55–12:50

🎙️ Las zonas se dibujan directamente sobre el mapa con Leaflet.draw. El polígono se guarda como lista de coordenadas en JSON, junto con nombre, color y descripción. Al editar, el polígono existente se carga y se puede modificar. Las estaciones pueden asociarse a una zona, y esa relación se usa en el mapa y en los filtros.

🖥️ Abrir `/zonas/`, crear una zona dibujando un polígono (puede estar pregrabado), guardarla y mostrar cómo aparece en el mapa principal.

📄 `templates/mapa.html`, `monitoreo/models.py` (Zona)

🔤 *Polígonos con Leaflet.draw · JSON ligero*

---

## 9. Comparación temporal y reportes · 12:50–14:15

🎙️ La comparación recibe dos periodos y un contaminante. Calcula el promedio por estación en cada periodo, la variación porcentual y el cambio global. El gráfico de barras enfrenta ambos periodos y la tabla ordena las estaciones por variación, para detectar dónde aumentó o disminuyó la concentración.

🎙️ Los reportes se construyen con `_datos_reporte`, que reutiliza las estadísticas y la distribución por niveles. El reporte por contaminante incluye promedios diarios y estaciones; el reporte por estación incluye el detalle diario. La exportación CSV se genera en el servidor con BOM UTF-8 para que Excel abra bien los acentos. El PDF se obtiene con la impresión del navegador y una hoja de estilos específica para impresión.

🖥️ Ir a `/comparar/`, ajustar los periodos, comparar y señalar la variación. Luego `/reportes/`, generar, mostrar la distribución, descargar el CSV y abrirlo en Excel. Cerrar con la vista previa de impresión.

📄 `monitoreo/views.py` (`comparar`, `_datos_reporte`, `reporte_csv`), `templates/reportes.html`

🔤 *Periodo A vs. B · CSV con BOM · PDF por impresión*

---

## 10. Modelo 3D · 14:15–15:10

🎙️ El modelo 3D se construye con Three.js. Se parte de un plano y se interpola la elevación de las estaciones para formar el relieve; cada vértice se colorea según la elevación o según el PM2.5. `OrbitControls` permite rotar, acercar y desplazar la cámara. El control de exageración vertical multiplica la altura, y los pines de las estaciones muestran su información al pasar el cursor.

🎙️ Es un DEM demostrativo: no carga un modelo digital de elevación real, pero el código está preparado para reemplazarlo por uno de mayor resolución. Esa limitación se declara en la interfaz y en el README.

🖥️ Abrir `/modelo-3d/`, rotar, cambiar el color a PM2.5, mover la exageración y mostrar el tooltip de una estación.

📄 `templates/modelo3d.html`, `static/vendor/three.min.js`

🔤 *Three.js · relieve interpolado · DEM demostrativo*

---

## 11. Importación CSV y Excel · 15:10–15:50

🎙️ La importación acepta archivos CSV y Excel de hasta ocho megabytes. Para estaciones, el administrador puede crear o actualizar por código. Para mediciones, el técnico carga filas con estación, fecha y concentraciones. Cada fila se valida de forma independiente: si una falla, se reporta el número de fila y el motivo, y el resto continúa. También hay plantillas CSV descargables.

🖥️ Abrir `/importar/`, descargar una plantilla, subir un archivo con un error deliberado y mostrar el reporte de errores.

📄 `monitoreo/views.py` (`importar`, `_leer_filas`), `templates/importar.html`

🔤 *Validación fila a fila · plantillas descargables*

---

## 12. Seguridad y configuración · 15:50–16:40

🎙️ La seguridad se apoya en el sistema de autenticación de Django: sesiones, CSRF en todos los formularios, contraseñas con validadores y permisos por rol. En producción, `DEBUG` está desactivado, la `SECRET_KEY` se genera aleatoriamente y se lee de una variable de entorno, y `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` se restringen a la IP real del servidor.

🎙️ Los umbrales son configurables desde la interfaz. El formulario valida que los límites sean crecientes: bajo menor que moderado, moderado menor que alto. Al guardar, el cambio se refleja en mapas, alertas y reportes sin tocar código.

🖥️ Mostrar `config/settings.py` (bloque de variables de entorno), luego `/administracion/umbrales/` y guardar un cambio. Señalar el mensaje de validación si se intenta un orden incorrecto.

📄 `config/settings.py`, `templates/umbrales.html`

🔤 *DEBUG=False · variables de entorno · umbrales validados*

---

## 13. Despliegue en AWS · 16:40–17:50

🎙️ El despliegue usa una instancia EC2 t3.micro con Ubuntu, en la región us-east-1, dentro de AWS Academy Learner Lab. El security group permite HTTP en el puerto 80 y SSH en el 22. La aplicación corre con un entorno virtual sobre Python 3.14, Gunicorn con dos workers administrado por systemd, y Nginx como proxy inverso que además sirve los estáticos. La URL pública es `http://34.207.236.174`.

🎙️ El aprovisionamiento está automatizado en `deploy/instalar_servidor.sh`: crea el archivo de variables con `DEBUG=False`, una `SECRET_KEY` aleatoria, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` restringidos a la IP; configura systemd y Nginx; aplica migraciones, carga los datos demo y recolecta estáticos. Los servicios quedan habilitados al arranque, así que sobreviven a un reinicio de la instancia.

🎙️ La verificación se hizo con peticiones reales contra la IP pública: el login responde 200, la autenticación redirige al panel, y el panel, el mapa, la API y los archivos estáticos responden 200. Los datos demo cargan 4 zonas, 10 estaciones —9 activas— y 3.213 mediciones con sus observaciones meteorológicas.

🎙️ Una precisión importante: como el laboratorio es temporal y no ofrece dominio ni certificado, se publica por HTTP. Además, si la instancia se recrea, la IP pública cambia; en ese caso hay que actualizarla en `deploy/instalar_servidor.sh` y volver a ejecutarlo.

🖥️ Mostrar la consola de EC2 (instancia running), la terminal con `systemctl status monitor-aire nginx --no-pager` y el navegador con `http://34.207.236.174`.

📄 `deploy/instalar_servidor.sh`, `deploy/configurar_aws_academy.ps1`, `requirements-prod.txt`, `deploy/verificar_servidor.sh`

🔤 *EC2 · Nginx · Gunicorn · systemd · IP pública*

---

## 14. Limitaciones, trabajo futuro y cierre · 17:50–18:30

🎙️ Limitaciones: SQLite no está pensado para alta concurrencia; el DEM es demostrativo; los datos son simulados; las teselas dependen de OpenStreetMap; y el laboratorio publica por HTTP sobre una IP temporal, sin dominio ni certificado. Trabajo futuro: migrar a PostgreSQL, integrar sensores IoT en tiempo real, usar un DEM real, notificaciones automáticas por correo y una API pública para terceros.

🎙️ AireVigía demuestra un flujo completo: captura, validación, análisis espacial y temporal, reportes y despliegue. Gracias por ver el video.

🖥️ Volver al dashboard, plano del logo y fundido a negro.

📄 `README.md` (limitaciones)

🔤 *PostgreSQL · IoT · DEM real · notificaciones*

---

## Anexo · Mapa de requisitos a minutos del video

| Requisito | Momento aproximado |
|---|---|
| RF-01 Información geográfica | 3:25 y 11:55 |
| RF-02 Visualización geoespacial | 10:00 y 14:15 |
| RF-03 Registro de contaminantes | 8:05 |
| RF-04 Meteorología | 8:05 |
| RF-05 Mapas de contaminación | 10:00 |
| RF-06 Zonas críticas | 6:40 y 10:00 |
| RF-07 Comparación temporal | 12:50 |
| RF-08 Reportes | 12:50 |
| RF-09 Usuarios y roles | 5:15 |
| RF-10 Configuración | 15:50 |

---

## Anexo · Checklist rápido del despliegue

```bash
# Entrar a la instancia
ssh -i Monitoreo-Aire-KEY.pem ubuntu@34.207.236.174

# Desplegar o volver a desplegar
cd ~/monitor_aire
bash deploy/instalar_servidor.sh

# Comprobar servicios y respuesta
systemctl status monitor-aire nginx --no-pager
curl -I http://34.207.236.174/login/
```

Si la IP cambia, actualízala en `deploy/instalar_servidor.sh` (en `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` y `server_name`) antes de volver a ejecutarlo.
