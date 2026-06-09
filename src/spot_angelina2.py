import sys
sys.path.insert(0, "/app/src")
from datetime import datetime
from zoneinfo import ZoneInfo
from loguru import logger
from parser import fetch_followers, get_platform_name
from sheets import write_results

logger.remove()
logger.add(sys.stderr, level="INFO")

TODAY = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y-%m-%d %H:%M")

TASKS = [
    ("Ангелина", "https://www.instagram.com/angelina_silence_?igsh=MXNpbjk2NDhzanczOQ%3D%3D&utm_source=qr"),
    ("Ангелина", "https://www.youtube.com/channel/UCNs55MCmI0PAt4ljMaGnMyA"),
]

results = []
for client_name, url in TASKS:
    platform = get_platform_name(url)
    logger.info(f"[{client_name}] Парсинг {platform}: {url}")
    try:
        count = fetch_followers(url, client_name)
        if count is not None:
            results.append({"date": TODAY, "client": client_name, "platform": platform, "followers": count})
            logger.success(f"  ✅ {client_name} → {platform}: {count:,}")
        else:
            logger.warning(f"  ❌ {platform}: не удалось")
    except Exception as e:
        logger.error(f"  ❌ {platform}: {e}")

if results:
    write_results(results)
logger.info(f"\n=== Итого: {len(results)} ===")
