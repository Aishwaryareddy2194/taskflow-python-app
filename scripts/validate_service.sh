#!/bin/bash
set -e
for attempt in $(seq 1 15); do
  if curl -fsS http://127.0.0.1:5000/health >/dev/null; then
    echo "TaskFlow health check passed."
    exit 0
  fi
  sleep 2
done
echo "TaskFlow did not become healthy."
systemctl status taskflow --no-pager || true
exit 1
