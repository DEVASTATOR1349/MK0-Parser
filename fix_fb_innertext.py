"""Fix fb function to use innerText instead of outerHTML regex."""
import re

with open("src/native.py", "r") as f:
    content = f.read()

# The function gets html via evaluate and searches for patterns in outerHTML
# This doesn't work because innerText differs from HTML (tags break regex)
# Solution: get innerText via evaluate and search that

# After getting html and closing browser, add innerText fallback
old_block = """            html = page.evaluate("() => document.documentElement.outerHTML")
            browser.close()

            # Проверяем ошибки
            if re.search(r"<title[^>]*>(?:Error|Ошибка)</title>", html):
                logger.warning(f"[{client_name}] Facebook вернул Error/Ошибка")
                FB_CACHE[url] = None
                return None

            # Логин-волл
            if "Этот контент сейчас недоступен" in html or "Выполните вход" in html:
                logger.info(f"[{client_name}] Facebook: приватный профиль / вход не выполнен")
                FB_CACHE[url] = None
                return None

            text = html.replace("\\u00a0", " ")

            # 1. Структурный: "N — подписчики" (текст)
            for pat in [
                r"([\\d ,.]+(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*подписчик",
                r"подписчик[^<]*>([\\d ,.]+)",
                r"([\\d ,.]+(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*follower",
            ]:
                m = re.search(pat, text, re.I)
                if m:
                    count = _fb_parse_count(m.group(1))
                    FB_CACHE[url] = count
                    return count

            # 2. JSON-поля
            for pat in [
                r"\"follower_count\"\\s*:\\s*(\\d+)",
                r"\"page_fans_count\"\\s*:\\s*(\\d+)",
                r"\"followers_count\"\\s*:\\s*(\\d+)",
                r"\"fan_count\"\\s*:\\s*(\\d+)",
            ]:
                m = re.search(pat, text, re.I)
                if m:
                    count = int(m.group(1))
                    FB_CACHE[url] = count
                    return count

            logger.info(f"[{client_name}] Facebook: не удалось определить подписчиков")
            FB_CACHE[url] = None
            return None"""

new_block = """            html = page.evaluate("() => document.documentElement.outerHTML")
            browser.close()

            # Проверяем ошибки
            if re.search(r"<title[^>]*>(?:Error|Ошибка)</title>", html):
                logger.warning(f"[{client_name}] Facebook вернул Error/Ошибка")
                FB_CACHE[url] = None
                return None

            # Логин-волл
            if "Этот контент сейчас недоступен" in html or "Выполните вход" in html:
                logger.info(f"[{client_name}] Facebook: приватный профиль / вход не выполнен")
                FB_CACHE[url] = None
                return None

            text = html.replace("\\u00a0", " ")

            # 1. JSON-поля (работают в raw HTML)
            for pat in [
                r"\"follower_count\"\\s*:\\s*(\\d+)",
                r"\"page_fans_count\"\\s*:\\s*(\\d+)",
                r"\"followers_count\"\\s*:\\s*(\\d+)",
                r"\"fan_count\"\\s*:\\s*(\\d+)",
            ]:
                m = re.search(pat, text, re.I)
                if m:
                    count = int(m.group(1))
                    FB_CACHE[url] = count
                    return count

            # 2. innerText для "N — подписчики" (чистый текст, без тегов)
            inner_text = page.evaluate("() => document.body.innerText")
            inner_text = inner_text.replace("\\u00a0", " ")
            for line in inner_text.split("\\n"):
                line = line.strip()
                if not line:
                    continue
                for pat in [
                    r"(\\d+[\\d ,.]*(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*подписчик",
                    r"(\\d+[\\d ,.]*(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*follower",
                ]:
                    m = re.search(pat, line, re.I)
                    if m:
                        count = _fb_parse_count(m.group(1))
                        FB_CACHE[url] = count
                        logger.info(f"[{client_name}] Facebook: {count} подписчиков (через innerText)")
                        return count

            logger.info(f"[{client_name}] Facebook: не удалось определить подписчиков")
            FB_CACHE[url] = None
            return None"""

if old_block in content:
    content = content.replace(old_block, new_block)
    with open("src/native.py", "w") as f:
        f.write(content)
    print("✅ Заменено")
else:
    print("❌ Блок не найден — проверь точное совпадение")
    # Show what's actually around the target area
    lines = content.split("\\n")
    for i, l in enumerate(lines):
        if "html = page.evaluate" in l and "outerHTML" in l:
            print(f"  Found at line {i+1}")
