#!/usr/bin/env bash
# Usage (from the project folder): bash deploy/setup_vm.sh https://NAME.vercel.app
set -euo pipefail
ORIGIN="${1%/}"; APP="$(pwd)"; WEB=/var/www/focvote
HOST="$(curl -4 -fsS https://ifconfig.me | tr . -).sslip.io"
sudo apt-get update
PKGS="libmysqlclient-dev build-essential pkg-config python3-dev python3-venv"
# Never replace a database server that is already here.
[ -x /usr/sbin/mysqld ] || [ -x /usr/sbin/mariadbd ] || PKGS="$PKGS mysql-server"
command -v certbot >/dev/null || PKGS="$PKGS certbot python3-certbot-nginx"
sudo apt-get install -y --no-remove $PKGS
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
grep -qE "^SECRET_KEY=.{40,}" .env || setenv SECRET_KEY "$(openssl rand -hex 48)"
setenv ALLOWED_HOSTS "$HOST,localhost,127.0.0.1"
setenv CSRF_TRUSTED_ORIGINS "$ORIGIN"
setenv STATIC_ROOT "$WEB/static"
setenv MEDIA_ROOT "$WEB/media"
chmod 600 .env
sudo mkdir -p $WEB/static $WEB/media
sudo chown -R "$USER" $WEB
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
# Demo accounts only on request: never on the server that runs a real election.
[ "${SEED_DEMO:-}" != 1 ] || .venv/bin/python manage.py seed_demo
sudo tee /etc/systemd/system/focvote.service >/dev/null <<UNIT
[Unit]
Description=FoCVote
After=network.target mysql.service
[Service]
User=$USER
WorkingDirectory=$APP
ExecStart=$APP/.venv/bin/gunicorn --workers 3 --timeout 60 --bind 127.0.0.1:8000 config.wsgi
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
# A separate nginx site: other sites on this server are not edited.
sudo tee /etc/nginx/sites-available/focvote >/dev/null <<NGINX
server {
    listen 80;
    server_name $HOST;
    client_max_body_size 3m;
    location /static/ { alias $WEB/static/; }
    location /media/ { alias $WEB/media/; }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
NGINX
sudo ln -sf /etc/nginx/sites-available/focvote /etc/nginx/sites-enabled/focvote
sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable focvote
sudo systemctl restart focvote
sudo systemctl reload nginx
sudo certbot --nginx -d "$HOST" --redirect --non-interactive --agree-tos --register-unsafely-without-email
if [ ! -f deploy/vercel/vercel.json ]; then  # keep a locked-down file
mkdir -p deploy/vercel
printf '{\n  "rewrites": [{ "source": "/(.*)", "destination": "https://%s/$1" }]\n}\n' "$HOST" > deploy/vercel/vercel.json
fi
echo "VM address: https://$HOST"
echo "Create the system administrator: .venv/bin/python manage.py createsysadmin"
