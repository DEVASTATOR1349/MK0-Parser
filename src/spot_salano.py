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
    ("SALANO", "https://www.instagram.com/salano_russia?igsh=MWZhOWRzbmFhOGRvYg%3D%3D&utm_source=qr"),
    ("SALANO", "https://www.youtube.com/@salano_russia"),
    ("SALANO", "https://www.facebook.com/share/1DYaci5PSk/?mibextid=wwXIfr"),
    ("SALANO", "https://www.tiktok.com/@salano_russia?_r=1&_t=ZG-958yZtdKxAP"),
    ("SALANO", "https://vk.ru/salano_russia"),
    ("SALANO", "https://rutube.ru/channel/25558038/"),
    ("SALANO", "https://ok.ru/group/70000048576561"),
    ("SALANO", "https://dzen.ru/headlife_beauty"),
    ("SALANO", "https://www.pinterest.com/iVa290517/"),
]

results = []
errors = []

for client_name, url in TASKS:
    platform = get_platform_name(url)
    logger.info(f"[{client_name}] {platform}: {url}")
    try:
        count = fetch_followers(url, client_name)
        if count is not None and count > 0:
            results.append({"date": TODAY, "client": client_name, "platform": platform, "followers": count})
            logger.success(f"  ✅ {platform}: {count:,}")
        elif count == 0:
            results.append({"date": TODAY, "client": client_name, "platform": platform, "followers": 0})
            logger.warning(f"  ⚠ {platform}: 0")
        else:
            errors.append({"date": TODAY[:10], "client": client_name, "link": url, "error": f"Не удалось ({platform})"})
            logger.warning(f"  ❌ {platform}: не удалось")
    except Exception as e:
        errors.append({"date": TODAY[:10], "client": client_name, "link": url, "error": str(e)[:200]})
        logger.error(f"  ❌ {platform}: {e}")

if results:
    write_results(results)
if errors:
    log_errors_batch(errors)
logger.info(f"\n=== SALANO: успешно {len(results)}, ошибок {len(errors)} ===")
