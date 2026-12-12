#!/usr/bin/env bash
set -euo pipefail

curl -fsSL -o /tmp/cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i /tmp/cloudflared.deb > /dev/null
cloudflared --version

sudo tee /etc/systemd/system/cloudflared-quick.service > /dev/null <<'EOF'
[Unit]
Description=Cloudflare Quick Tunnel para Monitor de Calidad del Aire
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/cloudflared tunnel --no-autoupdate --url http://localhost:80
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now cloudflared-quick
sleep 12
sudo journalctl -u cloudflared-quick --no-pager | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' | tail -1
