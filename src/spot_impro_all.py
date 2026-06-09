import sys
sys.path.insert(0, "/app/src")
from datetime import datetime
from zoneinfo import ZoneInfo
from loguru import logger
from parser import fetch_followers, get_platform_name
from sheets import write_results, log_errors_batch

logger.remove()
logger.add(sys.stderr, level="INFO")

TODAY = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y-%m-%d %H:%M")

TASKS = [
    ("Импровизация", "https://www.instagram.com/improvstudio.team?igsh=MTZ6Nm95MjkzZW1jdA%3D%3D&utm_source=qr"),
    ("Импровизация", "https://www.youtube.com/channel/UC8Lu2zl3YsNEFFnFtm5DZ4Q"),
    ("Импровизация", "https://www.facebook.com/profile.php?id=61589481524893"),
    ("Импровизация", "https://www.tiktok.com/@improvstudio_moscow"),
    ("Импровизация", "https://vk.com/improvstudio"),
    ("Импровизация", "https://rutube.ru/channel/76662564/shorts/"),
    ("Импровизация", "https://ok.ru/profile/910453753703"),
    ("Импровизация", "https://dzen.ru/user/db2agnfkcqdguwypfy0buvzc46y?share_to=link"),
    ("Импровизация", "https://ru.pinterest.com/improvstudioru/"),
]

results = []
errors = []

for client_name, url in TASKS:
    platform = get_platform_name(url)
    logger.info(f"[{client_name}] Парсинг {platform}: {url}")
    try:
        count = fetch_followers(url, client_name)
        if count is not None and count > 0:
            results.append({"date": TODAY, "client": client_name, "platform": platform, "followers": count})
            logger.success(f"  ✅ {client_name} → {platform}: {count:,}")
        elif count is not None and count == 0:
            results.append({"date": TODAY, "client": client_name, "platform": platform, "followers": 0})
            logger.warning(f"  ⚠ {client_name} → {platform}: 0")
        else:
            errors.append({"date": TODAY[:10], "client": client_name, "link": url, "error": f"Не удалось получить подписчиков ({platform})"})
            logger.warning(f"  ❌ {platform}: не удалось")
    except Exception as e:
        errors.append({"date": TODAY[:10], "client": client_name, "link": url, "error": str(e)[:200]})
        logger.error(f"  ❌ {platform}: {e}")

if results:
    write_results(results)
if errors:
    log_errors_batch(errors)

logger.info(f"\n=== Итого: успешно {len(results)}, ошибок {len(errors)} ===")
