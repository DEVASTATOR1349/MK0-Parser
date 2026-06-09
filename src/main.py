"""Точка входа парсера подписчиков.

TEST_MODE=true → по 1 ссылке на каждую платформу (не жрёт Apify).
"""

from __future__ import annotations

import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from loguru import logger

logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level:8}</level> | <cyan>{message}</cyan>",
    level="INFO",
)
logger.add(
    "logs/parser_{time:YYYY-MM-DD}.log",
    rotation="30 days",
    retention="3 months",
    level="DEBUG",
)

from config import ANOMALY_THRESHOLD, TEST_MODE
from sheets import read_links_sheet, write_results, log_errors_batch
from parser import get_platform_name, _detect_platform, batch_fetch_all, fetch_followers, get_apify_errors, get_banned_urls


def run():
    logger.info("=" * 50)
    logger.info("Запуск парсера подписчиков" + (" [ТЕСТОВЫЙ РЕЖИМ]" if TEST_MODE else ""))

    projects = read_links_sheet()
    if not projects:
        logger.warning("Нет проектов для парсинга")
        return

    today = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y-%m-%d")

    if TEST_MODE:
        _run_test(projects, today)
    else:
        _run_full(projects, today)


def _run_test(projects, today):
    """Тестовый режим: по 1 ссылке на каждую уникальную платформу."""
    logger.info("🧪 ТЕСТОВЫЙ РЕЖИМ: по 1 проверке на платформу\n")

    seen_platforms = {}
    for project in projects:
        for link in project["links"]:
            pk = _detect_platform(link)
            if pk and pk not in seen_platforms:
                seen_platforms[pk] = (project["name"], link)

    logger.info(f"Платформ для теста: {len(seen_platforms)}")
    all_results = []
    all_errors = []

    for pk, (client, link) in seen_platforms.items():
        platform_name = get_platform_name(link)
        logger.info(f"[тест] {client} → {platform_name} ({pk})")
        followers = fetch_followers(link, client)
        if followers is not None:
            all_results.append({
                "date": today, "client": client,
                "platform": platform_name, "followers": followers,
                "link": link,
            })
            logger.success(f"  ✅ {platform_name}: {followers} подписчиков")
            if followers > ANOMALY_THRESHOLD:
                anomaly_msg = (
                    f"Подозрительно много ({followers:,}), необходимо сверить вручную. "
                    f"Возможно парсится не тот профиль (ссылка: {link})"
                )
                all_errors.append({
                    "date": today, "client": client,
                    "link": link, "error": anomaly_msg,
                })
                logger.warning(f"  ⚠️ АНОМАЛИЯ: {anomaly_msg}")
        else:
            error_msg = "Не удалось получить подписчиков"
            if pk in ("instagram.com", "tiktok.com", "facebook.com"):
                error_msg += " (возможен сбой Apify: лимиты, токен или блокировка)"
            all_errors.append({
                "date": today, "client": client,
                "link": link, "error": error_msg,
            })
            logger.warning(f"  ❌ {platform_name}: не удалось")

    # Собираем ошибки Apify из парсера
    apify_errors = get_apify_errors()
    # Помечаем забаненные URL в результатах
    banned_urls = get_banned_urls()
    for r in all_results:
        if r['link'] in banned_urls:
            r['followers'] = 'Бан'
    for ae in all_errors:
        if ae.get('link') in banned_urls:
            ae['error'] = 'Аккаунт заблокирован/удалён'

    # Вливаем ошибки Apify (токены, лимиты, блокировки)
    for ae in apify_errors:
        all_errors.append({
            "date": today,
            "client": ae.get("client", ae.get("platform", "batch")),
            "link": ae.get("url", ae.get("urls", "")),
            "error": f"[Apify] {ae['error']}",
        })

    if all_errors:
        log_errors_batch(all_errors)
    if all_results:
        logger.info(f"\nЗапись {len(all_results)} результатов...")
        write_results(all_results)

    logger.info(f"\n{'=' * 50}")
    logger.info(f"Тест завершён! Успешно: {len(all_results)}, Ошибок: {len(all_errors)}")


def _run_full(projects, today):
    """Полный прогон по всем ссылкам с батчингом по платформам."""
    total_links = sum(len(p["links"]) for p in projects)
    logger.info(f"Проектов: {len(projects)}, ссылок: {total_links}")

    # ── Группируем ссылки по платформе ──
    platform_groups: dict[str, list[tuple[str, str]]] = {}
    url_to_project: dict[str, str] = {}

    for project in projects:
        name = project["name"]
        for link in project["links"]:
            pk = _detect_platform(link)
            if pk:
                platform_groups.setdefault(pk, []).append((name, link))
                url_to_project[link] = name
            else:
                url_to_project[link] = name

    logger.info(f"Платформ: {len(platform_groups)}")
    for pk, items in sorted(platform_groups.items()):
        logger.info(f"  {pk}: {len(items)} ссылок")
    logger.info("")

    # ── Батч-парсинг ──
    batch_results: dict[str, int | None] = batch_fetch_all(platform_groups)

    # ── Собираем ошибки Apify из парсера ──
    apify_errors = get_apify_errors()

    # ── Ретрай неудачных (только для парсибельных площадок) ──
    RETRY_SKIP_PLATFORMS = {"t.me", "x.com", "twitter.com", "snapchat.com", "likee.video"}
    retry_count = 0
    retry_success = 0

    for project in projects:
        name = project["name"]
        for link in project["links"]:
            if batch_results.get(link) is not None:
                continue  # уже спарсилось
            pk = _detect_platform(link)
            if pk in RETRY_SKIP_PLATFORMS:
                continue  # не парсим
            retry_count += 1
            logger.info(f"  🔄 Ретрай: {name} → {get_platform_name(link)}: {link}")
            try:
                count = fetch_followers(link, name)
                if count is not None:
                    batch_results[link] = count
                    retry_success += 1
                    logger.success(f"    ✅ Ретрай успешен: {count:,}")
                else:
                    logger.warning(f"    ❌ Ретрай не удался")
            except NameError as _ne:
                logger.error(f"    ❌ Ретрай NameError (stale bytecode): {_ne}")
                import importlib
                importlib.invalidate_caches()
                logger.warning("    ⚡ Кэш сброшен — на след. запуске должно работать")
            except Exception as e:
                logger.error(f"    ❌ Ретрай ошибка: {e}")

    if retry_count > 0:
        logger.info(f"  🔄 Ретрай: попыток {retry_count}, успешно {retry_success}")

    # Добираем ошибки Apify после ретраев
    apify_errors += get_apify_errors()

    # ── Собираем результаты ──
    all_results = []
    all_errors = []

    for project in projects:
        name = project["name"]
        for link in project["links"]:
            platform_name = get_platform_name(link)
            followers = batch_results.get(link)

            if followers is not None:
                all_results.append({
                    "date": today, "client": name,
                    "platform": platform_name, "followers": followers,
                    "link": link,
                })
                logger.success(f"  ✅ {name} → {platform_name}: {followers} подписчиков")
                # Детект аномальных цифр → в ошибки
                if followers > ANOMALY_THRESHOLD:
                    anomaly_msg = (
                        f"Подозрительно много ({followers:,}), необходимо сверить вручную. "
                        f"Возможно парсится не тот профиль (ссылка: {link})"
                    )
                    all_errors.append({
                        "date": today, "client": name,
                        "link": link, "error": anomaly_msg,
                    })
                    logger.warning(f"  ⚠️ АНОМАЛИЯ: {name} → {platform_name}: {anomaly_msg}")
            else:
                error_msg = "Не удалось получить подписчиков"
                # Уточняем для Apify-сбоев
                pk = _detect_platform(link)
                if pk in ("instagram.com", "tiktok.com", "facebook.com"):
                    error_msg += " (сбой Apify: лимиты/токен/блокировка аккаунта — проверьте вручную. Если аккаунт заблокирован — удалите ссылку из таблицы)"
                all_errors.append({
                    "date": today, "client": name,
                    "link": link, "error": error_msg,
                })

    # Помечаем забаненные URL в результатах
    banned_urls = get_banned_urls()
    for r in all_results:
        if r['link'] in banned_urls:
            r['followers'] = 'Бан'
    for ae in all_errors:
        if ae.get('link') in banned_urls:
            ae['error'] = 'Аккаунт заблокирован/удалён'

    # Вливаем ошибки Apify (токены, лимиты, блокировки)
    for ae in apify_errors:
        all_errors.append({
            "date": today,
            "client": ae.get("client", ae.get("platform", "batch")),
            "link": ae.get("url", ae.get("urls", "")),
            "error": f"[Apify] {ae['error']}",
        })

    if all_errors:
        log_errors_batch(all_errors)
    if all_results:
        write_results(all_results)

    success = len(all_results)
    logger.info(f"\n{'=' * 50}")
    logger.info(f"Готово! Успешно: {success}, Ошибок: {total_links - success}")


if __name__ == "__main__":
    run()
