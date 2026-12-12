"""Metadatos de contaminantes y niveles de calidad del aire."""

CONTAMINANTES = {
    "pm25": {
        "nombre": "PM2.5",
        "nombre_largo": "Material particulado PM2.5",
        "unidad": "µg/m³",
        "decimales": 1,
        "icono": "pm",
    },
    "pm10": {
        "nombre": "PM10",
        "nombre_largo": "Material particulado PM10",
        "unidad": "µg/m³",
        "decimales": 1,
        "icono": "pm",
    },
    "no2": {
        "nombre": "NO₂",
        "nombre_largo": "Dióxido de nitrógeno",
        "unidad": "ppm",
        "decimales": 4,
        "icono": "gas",
    },
    "so2": {
        "nombre": "SO₂",
        "nombre_largo": "Dióxido de azufre",
        "unidad": "ppm",
        "decimales": 4,
        "icono": "gas",
    },
    "co": {
        "nombre": "CO",
        "nombre_largo": "Monóxido de carbono",
        "unidad": "ppm",
        "decimales": 3,
        "icono": "gas",
    },
    "o3": {
        "nombre": "O₃",
        "nombre_largo": "Ozono",
        "unidad": "ppm",
        "decimales": 4,
        "icono": "gas",
    },
}

ORDEN_CONTAMINANTES = ["pm25", "pm10", "no2", "so2", "co", "o3"]

NIVELES = {
    "bajo": {"etiqueta": "Bajo", "color": "#16a34a", "clase": "nivel-bajo"},
    "moderado": {"etiqueta": "Moderado", "color": "#eab308", "clase": "nivel-moderado"},
    "alto": {"etiqueta": "Alto", "color": "#f97316", "clase": "nivel-alto"},
    "critico": {"etiqueta": "Crítico", "color": "#dc2626", "clase": "nivel-critico"},
    "sin-dato": {"etiqueta": "Sin dato", "color": "#94a3b8", "clase": "nivel-sin-dato"},
}

ROLES = {
    "administrador": {
        "nombre": "Administrador",
        "descripcion": "Gestiona usuarios, estaciones y configuración general.",
    },
    "tecnico": {
        "nombre": "Técnico ambiental",
        "descripcion": "Registra datos de monitoreo y variables meteorológicas.",
    },
    "analista": {
        "nombre": "Analista ambiental",
        "descripcion": "Consulta información, genera mapas y análisis comparativos.",
    },
    "consulta": {
        "nombre": "Usuario de consulta",
        "descripcion": "Visualiza mapas, indicadores y reportes.",
    },
}

ROLES_EDICION = ("administrador", "tecnico")


def metadatos(contaminante):
    return CONTAMINANTES.get(contaminante, CONTAMINANTES["pm25"])
