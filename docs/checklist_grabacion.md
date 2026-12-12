# Checklist de grabación · AireVigía

## 1. Antes de grabar (10 minutos)

- [ ] **Laboratorio AWS activo** (Learner Lab en verde) y la instancia `monitor-aire` en `Running`.
- [ ] Confirmar que **`http://34.207.236.174/login/`** responde (la IP cambia si se recrea la instancia).
- [ ] Probar el login con `admin / admin123` y navegar una vez por todas las páginas.
- [ ] Verificar que el mapa carga teselas (si aparece “Mapa base alternativo”, es aceptable, pero mejor grabar con OSM).
- [ ] Navegador en **pantalla completa (F11)**, zoom 100–110 %, sin barra de marcadores.
- [ ] Cerrar pestañas, WhatsApp, correo y notificaciones de Windows (Modo concentración).
- [ ] Perfil de navegador limpio o ventana de incógnito para que no aparezcan cuentas personales.
- [ ] Resolución de pantalla **1920×1080**.
- [ ] Micrófono probado (grabar 10 segundos y escuchar).
- [ ] Guion impreso o en segunda pantalla, no en la pantalla que se graba.

## 2. Configuración de OBS

| Ajuste | Valor |
|---|---|
| Resolución base | 1920×1080 |
| Resolución de salida | 1920×1080 |
| FPS | 30 |
| Grabación | MP4 o MKV, calidad “Alta” |
| Fuente | Captura de pantalla completa |
| Micrófono | 48 kHz, filtro de ruido activado |
| Escenas | Una por bloque, para facilitar cortes |

**Consejo:** graba la pantalla y la voz **por separado**. Si te equivocas en la voz, repites solo el audio; si te equivocas en la pantalla, repites solo el bloque visual.

## 3. Orden de grabación recomendado

### Video de marketing (4:30)

1. Bloque 1 · Apertura (ciudad/login).
2. Bloque 2 · Presentación y login.
3. Bloque 3 · Panel de control.
4. Bloque 4 · Mapa IDW/calor.
5. Bloque 5 · Estaciones y meteorología.
6. Bloque 6 · Comparación temporal.
7. Bloque 7 · Reportes y roles.
8. Bloque 8 · Modelo 3D e importación.
9. Bloque 9 · Cierre y créditos.

> Graba cada bloque 2–3 veces y elige la mejor toma. No intentes hacerlo todo de corrido.

### Video técnico (18:30)

1. Capítulo 0 · Introducción.
2. Capítulo 1 · Requisitos (README).
3. Capítulo 2 · Arquitectura (diagrama + terminal).
4. Capítulo 3 · Modelo de datos.
5. Capítulo 4 · Permisos.
6. Capítulo 5 · Servicios y panel.
7. Capítulo 6 · CRUD y validaciones.
8. Capítulo 7 · Mapa e IDW.
9. Capítulo 8 · Zonas.
10. Capítulo 9 · Comparación y reportes.
11. Capítulo 10 · Modelo 3D.
12. Capítulo 11 · Importación.
13. Capítulo 12 · Seguridad y umbrales.
14. Capítulo 13 · Despliegue AWS.
15. Capítulo 14 · Limitaciones y cierre.

## 4. Qué NO mostrar en pantalla

- [ ] Credenciales de AWS (Access Key, Secret Key, Session Token).
- [ ] El archivo `/etc/monitor-aire.env` con la `SECRET_KEY`.
- [ ] La llave privada `Monitoreo-Aire-KEY.pem`.
- [ ] Rutas personales con tu nombre de usuario si no son necesarias.
- [ ] Datos reales de terceros (el proyecto usa datos simulados).

## 5. Tomas que conviene pregrabar

- [ ] Recorrido del mapa con zoom y tooltip.
- [ ] Cambio IDW ↔ Calor.
- [ ] Rotación del modelo 3D.
- [ ] Dibujo de una zona con Leaflet.draw.
- [ ] Generación de reporte y vista previa de impresión.
- [ ] Descarga de CSV abierta en Excel.
- [ ] Cambio de umbrales y su efecto en el panel.

## 6. Riesgos frecuentes y solución

| Riesgo | Solución |
|---|---|
| La IP pública cambia | Confirmar `http://34.207.236.174` antes de grabar; si cambió, actualizarla en `deploy/instalar_servidor.sh` y redesplegar. |
| El lab se apaga a las ~4 h | Grabar en bloques y guardar cada toma al terminar. |
| El mapa queda gris | Esperar 6 s (respaldo Esri) o recargar con Ctrl+F5. |
| Notificación en pantalla | Activar Modo concentración y cerrar apps de mensajería. |
| Voz con eco | Usar audífonos con micrófono y grabar en habitación pequeña. |
| Se ve el cursor temblando | Movimientos lentos y pausados; editar los tiempos muertos. |

## 7. Postproducción

- [ ] Editor: CapCut, DaVinci Resolve o similar.
- [ ] Eliminar silencios y errores; cortes secos entre bloques.
- [ ] Música de fondo al 15–20 % del volumen de la voz.
- [ ] Rótulos con el mismo tipo de letra y color (verde teal `#0d9488`).
- [ ] Subtítulos en español (automáticos y corregidos).
- [ ] Transiciones suaves solo en el video de marketing.
- [ ] Exportar en **1080p, H.264, 30 fps**.
- [ ] Revisar el video completo antes de subirlo.

## 8. Entregables

```text
AireVigia_marketing_4m30.mp4
AireVigia_tecnico_18m30.mp4
```

**Descripción sugerida para el video técnico (YouTube):**

```text
Diseño técnico e implementación de AireVigía, un sistema Django para el
monitoreo de la calidad del aire. Arquitectura, modelo de datos, IDW,
reportes, roles y despliegue en AWS.

Capítulos:
00:00 Introducción
00:35 Requisitos RF-01 a RF-10
02:00 Arquitectura y stack
03:25 Modelo de datos
05:15 Permisos y roles
06:40 Panel y servicios
08:05 CRUD y validaciones
10:00 Mapa e interpolación IDW
11:55 Zonas de estudio
12:50 Comparación y reportes
14:15 Modelo 3D
15:10 Importación CSV/Excel
15:50 Seguridad y umbrales
16:40 Despliegue en AWS
17:50 Limitaciones y cierre
```

**Créditos:**

```text
AireVigía · Proyecto académico 2026
Datos de demostración de Bogotá D.C.
Mapas: © OpenStreetMap contributors · Alternativa: Esri
```
