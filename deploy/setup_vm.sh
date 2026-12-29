#!/usr/bin/env bash
# Usage (from the project folder): bash deploy/setup_vm.sh https://NAME.vercel.app
set -euo pipefail
ORIGIN="${1%/}"; APP="$(pwd)"; WEB=/var/www/focvote
HOST="$(curl -4 -fsS https://ifconfig.me | tr . -).sslip.io"
sudo apt-get update
sudo apt-get install -y mysql-server libmysqlclient-dev build-essential pkg-config python3-dev python3-venv caddy
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt gunicorn
[ -f .env ] || cp .env.example .env
setenv() { sed -i "/^$1=/d" .env; echo "$1=$2" >> .env; }
[ -z "$(tail -c1 .env)" ] || echo >> .env
DB_PASS="$(openssl rand -hex 24)"
sudo mysql -e "CREATE DATABASE IF NOT EXISTS focvote CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'focvote'@'localhost' IDENTIFIED BY '$DB_PASS';
ALTER USER 'focvote'@'localhost' IDENTIFIED BY '$DB_PASS';
GRANT ALL ON focvote.* TO 'focvote'@'localhost';
GRANT ALL ON test_focvote.* TO 'focvote'@'localhost';"
setenv DB_ENGINE mysql
setenv DB_PASSWORD "$DB_PASS"
setenv DEBUG False
setenv SECRET_KEY "$(openssl rand -hex 48)"
setenv ALLOWED_HOSTS "$HOST,localhost,127.0.0.1"
setenv CSRF_TRUSTED_ORIGINS "$ORIGIN"
setenv STATIC_ROOT "$WEB/static"
setenv MEDIA_ROOT "$WEB/media"
chmod 600 .env
sudo mkdir -p $WEB/static $WEB/media
sudo chown -R "$USER" $WEB
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py seed_demo
sudo tee /etc/systemd/system/focvote.service >/dev/null <<UNIT
[Unit]
Description=FoCVote
After=network.target mysql.service
[Service]
User=$USER
WorkingDirectory=$APP
ExecStart=$APP/.venv/bin/gunicorn --bind 127.0.0.1:8000 config.wsgi
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
[ -f /etc/caddy/Caddyfile.before-focvote ] || sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-focvote
sudo tee /etc/caddy/Caddyfile >/dev/null <<CADDY
$HOST {
    handle_path /static/* {
        root * $WEB/static
        file_server
    }
    handle_path /media/* {
        root * $WEB/media
        file_server
    }
    handle {
        reverse_proxy 127.0.0.1:8000
    }
}
CADDY
for p in 80 443; do sudo iptables -C INPUT -p tcp --dport $p -j ACCEPT 2>/dev/null || sudo iptables -I INPUT -p tcp --dport $p -j ACCEPT; done
if command -v netfilter-persistent >/dev/null; then sudo netfilter-persistent save; fi
sudo systemctl daemon-reload
sudo systemctl enable focvote
sudo systemctl restart focvote caddy
printf '{\n  "rewrites": [{ "source": "/(.*)", "destination": "https://%s/$1" }]\n}\n' "$HOST" > deploy/vercel/vercel.json
echo "VM address: https://$HOST"
