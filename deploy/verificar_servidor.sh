#!/usr/bin/env bash
cd "$HOME/monitor_aire"
set -a
eval "$(sudo cat /etc/monitor-aire.env)"
set +a

HOST="${DJANGO_ALLOWED_HOSTS%%,*}"
HOST="${HOST:-localhost}"

.venv/bin/python manage.py check
echo "--- cabeceras ($HOST) ---"
curl -s -I -H "Host: $HOST" http://127.0.0.1/login/ | grep -i -E 'HTTP/|referrer|server'
echo "--- paginas ---"
for r in / /estaciones/ /mediciones/ /meteorologia/ /zonas/ /mapa/ /reportes/ /comparar/ /modelo-3d/ /importar/ /api/mapa/; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -H "Host: $HOST" "http://127.0.0.1$r")
  echo "$r $code"
done
echo "--- estaticos ---"
for f in /static/css/app.css /static/js/app.js /static/vendor/leaflet.js; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -H "Host: $HOST" "http://127.0.0.1$f")
  echo "$f $code"
done
echo "--- teselas OSM con referer ---"
curl -s -o /dev/null -w '%{http_code}\n' -H "Referer: http://$HOST/mapa/" https://tile.openstreetmap.org/12/1205/1995.png
