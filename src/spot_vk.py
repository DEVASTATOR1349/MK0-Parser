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

TASKS = [
    ("ГинекологСюсан", "https://vk.com/club236407236"),
    ("Роксана", "https://vk.com/dr.roksana"),
    ("Импровизация", "https://vk.com/club236859918"),
    ("Медтайм", "https://vk.com/club236969759"),
]

results = []
errors = []

for client_name, url in TASKS:
    platform_name = "VK"
    logger.info(f"[{client_name}] Парсинг VK: {url}")
    try:
        count = fetch_followers(url, client_name)
        if count is not None:
            results.append({
                "date": TODAY,
                "client": client_name,
                "platform": platform_name,
                "followers": count,
            })
            logger.success(f"  ✅ {client_name} → VK: {count:,} подписчиков")
        else:
            errors.append({
                "date": TODAY[:10],
                "client": client_name,
                "link": url,
                "error": "VK: не удалось получить подписчиков",
            })
            logger.warning(f"  ❌ {client_name} → VK: не удалось")
    except Exception as e:
        errors.append({
            "date": TODAY[:10],
            "client": client_name,
            "link": url,
            "error": f"VK: {str(e)[:200]}",
        })
        logger.error(f"  ❌ {client_name} → VK: {e}")

if results:
    write_results(results)
if errors:
    log_errors_batch(errors)

logger.info(f"\n=== Итого: успешно {len(results)}, ошибок {len(errors)} ===")
