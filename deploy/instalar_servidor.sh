#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/monitor_aire"

# --- IP publica actual (sin escribirla a mano) -------------------------------
TOKEN=$(curl -s -m 3 -X PUT "http://169.254.169.254/latest/api/token" \
  -H "X-aws-ec2-metadata-token-ttl-seconds: 120" || true)
IP_PUBLICA=$(curl -s -m 3 ${TOKEN:+-H "X-aws-ec2-metadata-token: ${TOKEN}"} \
  "http://169.254.169.254/latest/meta-data/public-ipv4" || true)
if [ -z "$IP_PUBLICA" ]; then
  IP_PUBLICA=$(curl -s -m 5 https://ifconfig.me || true)
fi
if [ -z "$IP_PUBLICA" ]; then
  IP_PUBLICA="*"
fi
if [ "$IP_PUBLICA" = "*" ]; then
  CSRF_ORIGEN=""
else
  CSRF_ORIGEN="http://$IP_PUBLICA"
fi
echo "IP publica detectada: $IP_PUBLICA"

SECRET=$(./.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))")

sudo tee /etc/monitor-aire.env > /dev/null <<EOF
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=$SECRET
DJANGO_ALLOWED_HOSTS=$IP_PUBLICA
DJANGO_CSRF_TRUSTED_ORIGINS=$CSRF_ORIGEN
EOF
sudo chmod 600 /etc/monitor-aire.env

sudo tee /etc/systemd/system/monitor-aire.service > /dev/null <<'EOF'
[Unit]
Description=Monitor de Calidad del Aire
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/home/ubuntu/monitor_aire
EnvironmentFile=/etc/monitor-aire.env
ExecStart=/home/ubuntu/monitor_aire/.venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 --timeout 60 config.wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/nginx/sites-available/monitor-aire > /dev/null <<'EOF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    client_max_body_size 20M;

    location /static/ {
        alias /home/ubuntu/monitor_aire/staticfiles/;
        expires 7d;
        add_header Cache-Control "public";
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
EOF

sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/monitor-aire /etc/nginx/sites-enabled/monitor-aire
sudo nginx -t

set -a
eval "$(sudo cat /etc/monitor-aire.env)"
set +a

./.venv/bin/python manage.py migrate --noinput
./.venv/bin/python manage.py seed_demo
./.venv/bin/python manage.py collectstatic --noinput

sudo systemctl daemon-reload
sudo systemctl enable --now monitor-aire
sudo systemctl restart nginx

# --- Actualizacion automatica de la IP en cada arranque ----------------------
sudo install -m 755 deploy/actualizar_ip.sh /usr/local/bin/airevigia-ip

sudo tee /etc/systemd/system/airevigia-ip.service > /dev/null <<'EOF'
[Unit]
Description=Actualiza la IP publica de AireVigia
After=network-online.target monitor-aire.service nginx.service
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/bin/airevigia-ip

[Install]
WantedBy=multi-user.target
EOF

# Nginx (www-data) necesita atravesar /home/ubuntu para servir los estaticos
sudo usermod -aG ubuntu www-data

sudo systemctl daemon-reload
sudo systemctl enable airevigia-ip
sudo systemctl restart nginx

sleep 3
echo "gunicorn: $(sudo systemctl is-active monitor-aire)"
echo "nginx: $(sudo systemctl is-active nginx)"
curl -s -o /dev/null -w "login HTTP: %{http_code}\n" -H "Host: ${IP_PUBLICA}" http://127.0.0.1/login/
