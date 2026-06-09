"""Точечный парсинг конкретных клиентов и платформ."""

import sys
sys.path.insert(0, "/app/src")

from datetime import datetime
from zoneinfo import ZoneInfo
from loguru import logger
from parser import fetch_followers, get_platform_name, _detect_platform
from sheets import write_results, log_errors_batch

logger.remove()
logger.add(sys.stderr, level="INFO")

TODAY = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y-%m-%d %H:%M")

# Запрос: какие ссылки парсить
# Импровизация → Instagram, YouTube
# Медтайм → Instagram, YouTube
# Ангелина → Instagram, YouTube
# Роксана → TikTok

TASKS = [
    # (client_name, url)
    ("Импровизация", "https://www.instagram.com/improvstudio.ru"),
    ("Импровизация", "https://youtube.com/@improvstudio_moscow"),
    ("Медтайм", "https://www.instagram.com/medplus_clinic"),
    ("Медтайм", "https://www.youtube.com/@medplus.clinic"),
    ("Ангелина", "https://www.instagram.com/emptybowl__silence"),
    ("Ангелина", "https://www.youtube.com/@emptybowl-f3h"),
    ("Роксана", "https://www.tiktok.com/@dr.roksana_?_r=1&_t=ZG-95syv8ud3pp"),
]

results = []
errors = []

for client_name, url in TASKS:
    platform_key = _detect_platform(url)
    platform_name = get_platform_name(url)
    logger.info(f"[{client_name}] Парсинг {platform_name}: {url}")

    try:
        count = fetch_followers(url, client_name)
        if count is not None:
            results.append({
                "date": TODAY,
                "client": client_name,
                "platform": platform_name,
                "followers": count,
            })
            logger.success(f"  ✅ {client_name} → {platform_name}: {count:,} подписчиков")
        else:
            errors.append({
                "date": TODAY[:10],
                "client": client_name,
                "link": url,
                "error": f"Не удалось получить подписчиков для {platform_name}",
            })
            logger.warning(f"  ❌ {client_name} → {platform_name}: не удалось")
    except Exception as e:
        errors.append({
            "date": TODAY[:10],
            "client": client_name,
            "link": url,
            "error": f"Ошибка: {str(e)[:200]}",
        })
        logger.error(f"  ❌ {client_name} → {platform_name}: {e}")

# Пишем в таблицу
if results:
    write_results(results)
if errors:
    log_errors_batch(errors)

logger.info(f"\n=== Итого: успешно {len(results)}, ошибок {len(errors)} ===")
