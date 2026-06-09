#!/bin/bash
set -e

echo "=== Supercronic start ==="
# Запускаем supercronic в фоне
/usr/local/bin/supercronic /app/crontab &

echo "=== First run ==="
cd /app && /usr/local/bin/python src/main.py

echo "=== Container ready, supercronic running in background ==="
# Держим контейнер живым
exec tail -f /dev/null
