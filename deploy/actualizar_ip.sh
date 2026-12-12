#!/usr/bin/env bash
# Detecta la IP publica actual de la instancia y la aplica a la configuracion
# de AireVigia. Se ejecuta al arrancar el sistema (airevigia-ip.service).
set -euo pipefail

ENV_FILE="/etc/monitor-aire.env"

ip_publica() {
  local token ip
  # IMDSv2 (recomendado en EC2)
  token="$(curl -s -m 3 -X PUT "http://169.254.169.254/latest/api/token" \
    -H "X-aws-ec2-metadata-token-ttl-seconds: 120" || true)"
  ip="$(curl -s -m 3 ${token:+-H "X-aws-ec2-metadata-token: ${token}"} \
    "http://169.254.169.254/latest/meta-data/public-ipv4" || true)"
  # Respaldo externo si la metadata no responde
  if [ -z "${ip}" ]; then
    ip="$(curl -s -m 5 https://ifconfig.me || true)"
  fi
  printf '%s' "${ip}"
}

IP="$(ip_publica)"

if [ -z "${IP}" ]; then
  echo "No se pudo determinar la IP publica; se conserva la configuracion actual."
  exit 0
fi

if [ ! -f "${ENV_FILE}" ]; then
  echo "No existe ${ENV_FILE}; nada que actualizar."
  exit 0
fi

if grep -q '^DJANGO_ALLOWED_HOSTS=' "${ENV_FILE}"; then
  sudo sed -i "s|^DJANGO_ALLOWED_HOSTS=.*|DJANGO_ALLOWED_HOSTS=${IP}|" "${ENV_FILE}"
else
  echo "DJANGO_ALLOWED_HOSTS=${IP}" | sudo tee -a "${ENV_FILE}" > /dev/null
fi

if grep -q '^DJANGO_CSRF_TRUSTED_ORIGINS=' "${ENV_FILE}"; then
  sudo sed -i "s|^DJANGO_CSRF_TRUSTED_ORIGINS=.*|DJANGO_CSRF_TRUSTED_ORIGINS=http://${IP}|" "${ENV_FILE}"
else
  echo "DJANGO_CSRF_TRUSTED_ORIGINS=http://${IP}" | sudo tee -a "${ENV_FILE}" > /dev/null
fi

sudo systemctl restart monitor-aire
echo "IP publica aplicada: ${IP}"
