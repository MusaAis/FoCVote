#!/usr/bin/env bash
# Usage, from the project folder: bash deploy/update.sh
set -euo pipefail
git pull --ff-only
.venv/bin/pip install -q -r requirements.txt gunicorn
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
grep -q -- "--workers" /etc/systemd/system/focvote.service ||
  sudo sed -i "s/gunicorn --bind/gunicorn --workers 3 --timeout 60 --bind/" /etc/systemd/system/focvote.service
sudo systemctl daemon-reload
sudo systemctl restart focvote
echo "Updated."
