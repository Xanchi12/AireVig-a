# Guion · Video de marketing

**Proyecto:** AireVigía · Sistema de monitoreo de contaminación del aire
**Duración objetivo:** 4:30 (rango permitido: 3–5 min)
**Idioma:** español
**Tono:** cercano, profesional, optimista
**Voz:** una persona (puede ser la misma del video técnico)
**Música:** corporativa/ambiental suave, sin letra; sube en el cierre
**Dirección vigente:** `http://34.207.236.174`

> **Antes de grabar:** abre `http://34.207.236.174/login/`, entra con `admin / admin123` y deja el navegador en pantalla completa (F11), zoom 100–110 %, sin pestañas visibles ni notificaciones.

---

## Bloques

| Tiempo | Narración | Acción en pantalla | Texto en pantalla |
|---|---|---|---|
| **0:00–0:25** | Cada día respiramos miles de veces. Pero no vemos lo que hay en el aire… ni cómo cambia en cada calle, en cada hora, en cada zona de la ciudad. ¿Y si esos datos invisibles se pudieran convertir en decisiones claras? | Plano de ciudad (stock o timelapse) → fundido a la pantalla de login de AireVigía con zoom lento. | *La calidad del aire no se ve. Los datos sí.* |
| **0:25–0:55** | Este es AireVigía: un sistema de monitoreo de la contaminación del aire. Registra seis contaminantes, los cruza con temperatura, viento y humedad, y los convierte en mapas, alertas y reportes. Todo desde el navegador, en español, y con un rol para cada persona del equipo. | Clic en la tarjeta **Admin** (autocompleta credenciales) → **Ingresar al sistema**. Aparece el panel de control. | *AireVigía · Monitoreo ambiental* |
| **0:55–1:25** | El panel de control resume la operación en segundos: promedio del contaminante seleccionado, estaciones activas, alertas y la tendencia de los últimos catorce días. Los niveles —bajo, moderado, alto y crítico— se calculan con umbrales que la propia organización puede ajustar. | Cambiar **PM2.5 → PM10** en el selector. Pasar el cursor por la gráfica de tendencia. Desplazarse hasta **Estaciones en alerta**. | *Indicadores en tiempo casi real · 6 contaminantes* |
| **1:25–2:05** | En el mapa, las mediciones puntuales se transforman en una superficie continua mediante interpolación IDW. Se elige el contaminante, la fecha de corte y la capa: interpolación o mapa de calor. Las estaciones y las zonas se superponen, y la leyenda clasifica cada valor por umbrales. Así, las zonas críticas aparecen de un vistazo. | Ir a **Mapa de contaminación**. Alternar **IDW ↔ Calor**. Cambiar la fecha. Activar y desactivar **Zonas de estudio**. Hacer clic en una estación para ver su tooltip. | *Interpolación IDW · Mapa de calor · Zonas críticas* |
| **2:05–2:35** | Cada color tiene detrás una estación real: código, ubicación, elevación, zona y estado. En su ficha se consulta el historial y las últimas mediciones. Y como el viento y la humedad explican buena parte del comportamiento de los contaminantes, la meteorología se registra y se filtra junto a la calidad del aire. | Ir a **Estaciones** → abrir **Kennedy** → desplazarse por la ficha. Luego **Meteorología** → aplicar un filtro. | *10 estaciones · 4 zonas · Meteorología integrada* |
| **2:35–3:05** | ¿Mejoró o empeoró? La comparación temporal enfrenta dos periodos para el mismo contaminante, calcula la variación porcentual por estación y muestra el cambio global. Lo que antes era una intuición, ahora es una cifra con contexto. | Ir a **Comparación temporal**. Ajustar periodo A y periodo B. Pulsar **Comparar**. Mostrar el gráfico y la lista de variación por estación. | *Periodo A vs. Periodo B · Variación %* |
| **3:05–3:35** | Con esos hallazgos se generan reportes por contaminante o por estación, con distribución por niveles, detalle diario y exportación a CSV. El documento se imprime o se guarda como PDF desde el navegador. Y como no todos deben hacer lo mismo, el sistema distingue cuatro roles: administrador, técnico, analista y consulta. | Ir a **Reportes** → **Generar**. Mostrar la barra de distribución. Pulsar **Imprimir / PDF** y cerrar la vista previa. Luego **Usuarios y roles**. | *Reportes · CSV · PDF · 4 roles* |
| **3:35–4:00** | Para el análisis territorial, un modelo 3D del terreno permite ver el relieve y colorearlo por elevación o por concentración de PM2.5. Y para no empezar de cero, la carga masiva acepta archivos CSV y Excel, con validación fila a fila y reporte de errores. | Ir a **Modelo 3D**: rotar con el mouse, cambiar a **PM2.5**, mover la **exageración vertical**. Luego **Importar datos**. | *Modelo 3D · Importación CSV / Excel* |
| **4:00–4:30** | AireVigía convierte mediciones dispersas en información útil para técnicos, analistas y ciudadanía. Porque cuidar el aire empieza por entenderlo. AireVigía: respira datos, decide con evidencia. | Volver al **Panel de control**. Plano del logo. Fundido a negro con créditos. | *AireVigía · Proyecto académico 2026 · Datos de demostración* |

---

## Tomas de apoyo (opcionales)

Si no tienes metraje de ciudad, usa estas alternativas:

1. **Apertura:** la propia pantalla de login con un zoom lento y desenfoque de fondo.
2. **Transiciones:** barridos laterales suaves entre páginas; evita cortes bruscos.
3. **Cierre:** captura del mapa con la capa de calor y el logo encima.

## Notas de locución

- Habla a ~140 palabras por minuto. Las pausas marcadas con puntos suspensivos son reales: úsalas.
- Pronuncia “AireVigía” como *ai-re-vi-GÍ-a*.
- No leas el texto en pantalla: la narración y los rótulos se complementan.
- Graba la voz por bloques (uno por fila) y luego únelos; es más fácil repetir 20 segundos que 4 minutos.
- Si te equivocas, repite desde el inicio del bloque, no desde la palabra.

## Notas de producción

- La aplicación se publica por **HTTP** en `http://34.207.236.174`; no hay HTTPS porque el laboratorio de AWS Academy no ofrece dominio ni certificado. Si el navegador muestra una advertencia, continúa: es el comportamiento esperado.
- Graba con la instancia en `Running` y verifica antes que `http://34.207.236.174/login/` responda.
- Si la instancia se recrea, la IP pública cambia; actualiza la dirección en este guion y en `deploy/instalar_servidor.sh` antes de grabar.
- Para el video no necesitas mostrar la terminal: todo el recorrido es desde el navegador.

## Créditos finales sugeridos

```text
AireVigía · Sistema de monitoreo de contaminación del aire
Proyecto académico · 2026
Datos de demostración de Bogotá D.C.
Mapas: © OpenStreetMap contributors · Teselas alternativas: Esri
```
