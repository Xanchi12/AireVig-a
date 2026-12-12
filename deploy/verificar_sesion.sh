#!/usr/bin/env bash
cd "$HOME/monitor_aire"
set -a
eval "$(sudo cat /etc/monitor-aire.env)"
set +a
export DJANGO_SETTINGS_MODULE=config.settings

.venv/bin/python - <<'PY'
import os
import django

django.setup()
from django.test import Client

host = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost").split(",")[0].strip() or "localhost"
c = Client()
print("login admin:", c.login(username="admin", password="admin123"))
rutas = ["/", "/estaciones/", "/mediciones/", "/meteorologia/", "/zonas/", "/mapa/",
         "/reportes/", "/comparar/", "/modelo-3d/", "/importar/", "/api/mapa/?contaminante=pm25"]
for r in rutas:
    resp = c.get(r, SERVER_NAME=host)
    print(f"{r} {resp.status_code}")
PY
