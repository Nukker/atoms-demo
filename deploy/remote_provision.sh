#!/usr/bin/env bash
# Runs ON the Tencent Cloud server. Invoked by deploy.sh after files are synced.
# Idempotent: safe to run repeatedly. Sets up venv, systemd, nginx, and starts everything.
set -euo pipefail

REMOTE_DIR="/var/www/atoms-demo"
SERVER_IP="${SERVER_IP:-_}"

echo "==> [remote] Setting up Python venv + dependencies"
cd "$REMOTE_DIR/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -q -r requirements.txt

echo "==> [remote] Hardening .env for production"
# Replace the default JWT secret with a strong random one (only on first deploy,
# so existing user tokens keep working on redeploys).
if grep -q '^JWT_SECRET=change-me-in-production' .env 2>/dev/null; then
  NEW_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
  sed -i "s#^JWT_SECRET=.*#JWT_SECRET=${NEW_SECRET}#" .env
  echo "    generated a new JWT_SECRET"
fi
# The SPA is served same-origin via nginx, so CORS isn't strictly needed, but
# adding the public IP is harmless and helps if the API is ever hit directly.
if grep -q '^CORS_ORIGINS=' .env && ! grep -q "http://${SERVER_IP}" .env; then
  sed -i "s#^CORS_ORIGINS=.*#&,http://${SERVER_IP}#" .env
fi

echo "==> [remote] Installing systemd unit"
cat > /etc/systemd/system/atoms-demo.service <<UNIT
[Unit]
Description=Atoms Demo FastAPI backend
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=${REMOTE_DIR}/backend
EnvironmentFile=${REMOTE_DIR}/backend/.env
ExecStart=${REMOTE_DIR}/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

echo "==> [remote] Installing nginx site"
# nginx layout differs: Debian uses sites-available/enabled; RHEL uses conf.d.
if [ -d /etc/nginx/sites-available ]; then
  NGINX_SITE=/etc/nginx/sites-available/atoms-demo
  NGINX_LINK=/etc/nginx/sites-enabled/atoms-demo
else
  NGINX_SITE=/etc/nginx/conf.d/atoms-demo.conf
  NGINX_LINK=""
fi

# nginx variables are escaped (\$) so they stay literal; shell vars expand.
cat > "$NGINX_SITE" <<NGINX
server {
    listen 80 default_server;
    server_name ${SERVER_IP};

    root ${REMOTE_DIR}/frontend/dist;
    index index.html;

    # SPA fallback for vue-router history mode.
    location / {
        try_files \$uri \$uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;

        # SSE: flush generation stream events immediately.
        proxy_buffering off;
        proxy_cache off;
        proxy_set_header Connection '';
        chunked_transfer_encoding off;
        proxy_read_timeout 3600s;
    }
}
NGINX

if [ -n "$NGINX_LINK" ]; then
  ln -sf "$NGINX_SITE" "$NGINX_LINK"
  rm -f /etc/nginx/sites-enabled/default
else
  # RHEL: the stock nginx.conf ships its own `listen 80 default_server` block,
  # which collides with ours. Neutralize the default server if present.
  if [ -f /etc/nginx/nginx.conf ] && grep -q "default_server" /etc/nginx/nginx.conf; then
    sed -i 's/listen\(.*\)default_server/listen\1/g' /etc/nginx/nginx.conf || true
  fi
fi

echo "==> [remote] Configuring SELinux (RHEL/CentOS) to allow nginx -> backend"
# On CentOS, SELinux enforcing blocks nginx from opening the proxy connection
# to 127.0.0.1:8000. This boolean is the standard fix; ignore if SELinux absent.
if command -v getenforce >/dev/null 2>&1 && [ "$(getenforce)" != "Disabled" ]; then
  setsebool -P httpd_can_network_connect 1 || true
fi

echo "==> [remote] Starting services"
systemctl daemon-reload
systemctl enable atoms-demo >/dev/null 2>&1 || true
systemctl restart atoms-demo
nginx -t
systemctl enable nginx >/dev/null 2>&1 || true
systemctl restart nginx

# Open the OS-level firewall for HTTP. Supports both firewalld (RHEL/CentOS)
# and ufw (Debian/Ubuntu). This does NOT touch the Tencent Cloud security
# group — that must be opened in the console.
if command -v firewall-cmd >/dev/null 2>&1 && systemctl is-active --quiet firewalld; then
  firewall-cmd --permanent --add-service=http >/dev/null 2>&1 || true
  firewall-cmd --reload >/dev/null 2>&1 || true
elif command -v ufw >/dev/null 2>&1 && ufw status | grep -q "Status: active"; then
  ufw allow 80/tcp || true
fi

echo "==> [remote] Health check"
sleep 2
if curl -fsS http://127.0.0.1:8000/api/health; then
  echo ""
  echo "==> [remote] Backend is healthy."
else
  echo ""
  echo "!! Backend health check failed. Inspect logs with: journalctl -u atoms-demo -n 50"
  exit 1
fi
