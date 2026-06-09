import re, sys

with open("/root/Apify-test-Parcer/src/main.py", "r") as f:
    code = f.read()

# Ищем строку "if all_results:" перед записью в _run_full
# Вставляем блок ретрая после batch_fetch_all и до сбора результатов
old_block = """    # ── Батч-парсинг ──
    batch_results: dict[str, int | None] = batch_fetch_all(platform_groups)

    # ── Собираем результаты ──
    all_results = []
    all_errors = []"""

new_block = """    # ── Батч-парсинг ──
    batch_results: dict[str, int | None] = batch_fetch_all(platform_groups)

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
            except Exception as e:
                logger.error(f"    ❌ Ретрай ошибка: {e}")

    if retry_count > 0:
        logger.info(f"  🔄 Ретрай: попыток {retry_count}, успешно {retry_success}")

    # ── Собираем результаты ──
    all_results = []
    all_errors = []"""

if old_block not in code:
    print("ERROR: old block not found")
    sys.exit(1)

code = code.replace(old_block, new_block)

with open("/root/Apify-test-Parcer/src/main.py", "w") as f:
    f.write(code)

print("OK - main.py patched with retry block")
