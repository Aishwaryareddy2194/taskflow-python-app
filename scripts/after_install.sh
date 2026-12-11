#!/bin/bash
set -euo pipefail

APP_DIR="/opt/taskflow"
APP_USER="ec2-user"

# Amazon Linux 2023 uses python3; Ubuntu also supports this command.
if ! command -v python3 >/dev/null 2>&1; then
  if command -v dnf >/dev/null 2>&1; then
    dnf install -y python3 python3-pip
  elif command -v apt-get >/dev/null 2>&1; then
    apt-get update -y
    apt-get install -y python3 python3-venv python3-pip
  fi
fi

id "$APP_USER" >/dev/null 2>&1 || APP_USER="ubuntu"
mkdir -p "$APP_DIR/instance"
chown -R "$APP_USER":"$APP_USER" "$APP_DIR"
chmod +x "$APP_DIR/scripts/"*.sh

sudo -u "$APP_USER" python3 -m venv "$APP_DIR/venv"
sudo -u "$APP_USER" "$APP_DIR/venv/bin/pip" install --upgrade pip
sudo -u "$APP_USER" "$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt"

cat > /etc/systemd/system/taskflow.service <<EOF
[Unit]
Description=TaskFlow Flask Application
After=network.target

[Service]
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
Environment=PORT=5000
Environment=SECRET_KEY=replace-this-with-a-long-random-value
ExecStart=$APP_DIR/venv/bin/gunicorn --workers 2 --bind 0.0.0.0:5000 app:app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

chown -R "$APP_USER":"$APP_USER" "$APP_DIR/instance"
systemctl daemon-reload
systemctl enable taskflow
