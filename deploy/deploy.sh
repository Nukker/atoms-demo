#!/usr/bin/env bash
#
# Deploy Atoms Demo to a Tencent Cloud lightweight server.
#
# Usage (run from the repo root or the deploy/ dir):
#   ./deploy/deploy.sh
#
# Prerequisites:
#   - macbook.pem SSH key in the current dir (or set KEY=path/to/key.pem)
#   - Node + npm locally (to build the frontend)
#   - rsync + ssh locally
#   - The server runs Ubuntu/Debian with apt (script installs python3/nginx if missing)
#
# What it does:
#   1. Builds the frontend locally (npm run build -> frontend/dist)
#   2. Ensures python3, venv, nginx, rsync exist on the server
#   3. rsyncs backend/ (incl. .env) and frontend/dist to the server
#   4. Runs deploy/remote_provision.sh on the server (venv, systemd, nginx, start)
#
set -euo pipefail

# ---- Config (override via env) --------------------------------------------
SERVER_IP="${SERVER_IP:-43.139.43.172}"
SSH_USER="${SSH_USER:-root}"
KEY="${KEY:-macbook.pem}"
REMOTE_DIR="/var/www/atoms-demo"

# ---- Resolve paths ---------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

if [ ! -f "$KEY" ]; then
  echo "!! SSH key '$KEY' not found in $(pwd)."
  echo "   Put macbook.pem here, or run: KEY=/path/to/key.pem ./deploy/deploy.sh"
  exit 1
fi
chmod 600 "$KEY" 2>/dev/null || true

if [ ! -f "backend/.env" ]; then
  echo "!! backend/.env not found. Create it from backend/.env.example (with your"
  echo "   ANTHROPIC_AUTH_TOKEN) before deploying."
  exit 1
fi

SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new ${SSH_USER}@${SERVER_IP}"

echo "==> [1/5] Building frontend locally"
( cd frontend && npm install && npm run build )

echo "==> [2/5] Ensuring server prerequisites (python3, nginx, rsync)"
$SSH bash -s <<'BOOTSTRAP'
set -e

# Detect the package manager (Debian/Ubuntu -> apt; TencentOS/CentOS/OpenCloudOS -> dnf/yum).
if command -v apt-get >/dev/null 2>&1; then
  PM=apt
elif command -v dnf >/dev/null 2>&1; then
  PM=dnf
elif command -v yum >/dev/null 2>&1; then
  PM=yum
else
  echo "!! No supported package manager (apt/dnf/yum) found on the server." >&2
  exit 1
fi
echo "    package manager: $PM"

install_pkgs() {
  case "$PM" in
    apt)
      export DEBIAN_FRONTEND=noninteractive
      apt-get update -qq
      # python3-venv is a separate package on Debian/Ubuntu.
      apt-get install -y -qq python3 python3-venv python3-pip nginx rsync curl
      ;;
    dnf|yum)
      # On RHEL-family, venv ships inside python3; nginx may live in EPEL on
      # older CentOS (harmless if already present / not needed).
      $PM install -y python3 python3-pip nginx rsync curl || {
        $PM install -y epel-release || true
        $PM install -y python3 python3-pip nginx rsync curl
      }
      ;;
  esac
}
install_pkgs

# Pre-create the full directory tree. The macOS-bundled rsync (2.6.9) can't
# create nested parent dirs (no --mkpath), so we make them here.
mkdir -p /var/www/atoms-demo/backend
mkdir -p /var/www/atoms-demo/frontend/dist
mkdir -p /var/www/atoms-demo/deploy
BOOTSTRAP

echo "==> [3/5] Syncing backend to server"
rsync -az --delete \
  -e "ssh -i $KEY -o StrictHostKeyChecking=accept-new" \
  --exclude '.venv' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude 'tests' \
  --exclude '*.db' \
  --exclude '*.sqlite*' \
  backend/ "${SSH_USER}@${SERVER_IP}:${REMOTE_DIR}/backend/"

echo "==> [4/5] Syncing frontend build to server"
rsync -az --delete \
  -e "ssh -i $KEY -o StrictHostKeyChecking=accept-new" \
  frontend/dist/ "${SSH_USER}@${SERVER_IP}:${REMOTE_DIR}/frontend/dist/"

# Ship the provisioner too so we run a known-good copy on the server.
rsync -az -e "ssh -i $KEY -o StrictHostKeyChecking=accept-new" \
  deploy/remote_provision.sh "${SSH_USER}@${SERVER_IP}:${REMOTE_DIR}/deploy/remote_provision.sh"

echo "==> [5/5] Provisioning + starting services on server"
$SSH "SERVER_IP='${SERVER_IP}' bash ${REMOTE_DIR}/deploy/remote_provision.sh"

cat <<DONE

============================================================
 Deploy complete.

 App URL:  http://${SERVER_IP}/

 IMPORTANT — Tencent Cloud firewall:
   Port 80 must be opened in the lightweight server's
   firewall in the Tencent Cloud console (防火墙 rules),
   NOT just the OS firewall. Open TCP 80 (and 443 if you
   add HTTPS) there or the site won't be reachable.

 Useful commands on the server:
   journalctl -u atoms-demo -f     # backend logs
   systemctl restart atoms-demo    # restart backend
   systemctl status nginx          # nginx status
============================================================
DONE
