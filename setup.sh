#!/bin/bash
# Installs Downly on a new Ubuntu server. Run as root. Optional settings: DOMAIN, FEEDBACK_TO, RESEND_API_KEY.
set -euo pipefail
command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh
command -v git >/dev/null || { apt-get update && apt-get install -y git; }
[ -d /opt/downly ] || git clone https://github.com/hamza-mazhar/Downly.git /opt/downly
cd /opt/downly
if [ ! -f .env ]; then
  # Without a domain, sslip.io turns the server's IP address into a free name that supports HTTPS.
  DOMAIN=${DOMAIN:-$(curl -4 -fsS https://api.ipify.org).sslip.io}
  (umask 077; printf 'DOMAIN=%s\nFEEDBACK_TO=%s\nRESEND_API_KEY=%s\n' "$DOMAIN" "${FEEDBACK_TO:-}" "${RESEND_API_KEY:-}" > .env)
fi
docker compose up -d --build
echo "Downly: https://$(sed -n 's/^DOMAIN=//p' .env)"
