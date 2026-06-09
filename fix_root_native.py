"""Update root native.py: add cookies + blocking + better regex to FB function"""
with open("native.py", "r") as f:
    content = f.read()

# Find the _fb_playwright() function and the FB function
# We need to:
# 1. Add cookies loading to the FB function
# 2. Add resource blocking  
# 3. Add JSON field search
# 4. Fix regex for "тыс"

# The current FB function is:
old_func = """def facebook_followers(url: str, client_name: str) -> int | None:
    \"\"\"Facebook: Playwright через российский прокси → парсинг HTML.\"\"\"
    if url in FB_CACHE:
        return FB_CACHE[url]

    if not FB_PROXY:
        logger.warning(f\"[{client_name}] FB_PROXY не задан, пропускаю Facebook\")
        return None

    # Чистим URL от мусора
    clean_url = url.split('&mibextid')[0].split('?mibextid')[0].split('&sk=')[0]
    clean_url = clean_url.split('&rdid=')[0].split('&share_url=')[0].rstrip('?')

    # Парсим прокси-строку
    # Формат: http://user:pass@host:port
    proxy_match = re.match(r'https?://([^:]+):([^@]+)@([^:]+):(\\d+)', FB_PROXY)
    if not proxy_match:
        logger.error(f\"[{client_name}] FB_PROXY в неверном формате: нужен http://user:pass@host:port\")
        return None
    proxy_user, proxy_pass, proxy_host, proxy_port = proxy_match.groups()

    SyncPlaywright = _fb_playwright()

    try:
        with SyncPlaywright() as p:
            browser = p.chromium.launch(
                headless=True,
                proxy={
                    'server': f'http://{proxy_host}:{proxy_port}',
                    'username': proxy_user,
                    'password': proxy_pass,
                },
                args=['--disable-blink-features=AutomationControlled']
            )
            ctx = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36'
            )
            page = ctx.new_page()
            page.goto(clean_url, timeout=20000, wait_until='domcontentloaded')
            page.wait_for_timeout(4000)
            text = page.inner_text('body')
            browser.close()

            # Логин-волл
            if 'Этот контент сейчас недоступен' in text or 'Выполните вход' in text:
                logger.info(f\"[{client_name}] Facebook: приватный профиль\")
                FB_CACHE[url] = None
                return None

            # Парсим: «число( тыс.)? [—–-] подписчик»
            text_clean = text.replace('\\u00a0', ' ')
            m = re.search(r'([\\d ,]+(?:\\s*тыс\\.?)?)\\s*(?:[—–-]\\s*)?подписчик', text_clean, re.I)
            if m:
                count = _fb_parse_count(m.group(1))
                FB_CACHE[url] = count
                return count

            logger.debug(f\"[{client_name}] Facebook: нет подписчиков в тексте (title={page})\")
            FB_CACHE[url] = None
            return None

    except Exception as e:
        logger.warning(f\"[{client_name}] Playwright error: {str(e)[:150]}\")
        FB_CACHE[url] = None
        return None"""

new_func = """def facebook_followers(url: str, client_name: str) -> int | None:
    \"\"\"Facebook: Playwright через прокси + cookies → парсинг HTML + innerText.\"\"\"
    if url in FB_CACHE:
        return FB_CACHE[url]

    if not FB_PROXY:
        logger.warning(f\"[{client_name}] FB_PROXY не задан, пропускаю Facebook\")
        return None

    # Чистим URL от мусора
    clean_url = url.split('&mibextid')[0].split('?mibextid')[0].split('&sk=')[0]
    clean_url = clean_url.split('&rdid=')[0].split('&share_url=')[0].rstrip('?')

    # Парсим прокси-строку
    proxy_match = re.match(r'https?://([^:]+):([^@]+)@([^:]+):(\\d+)', FB_PROXY)
    if not proxy_match:
        logger.error(f\"[{client_name}] FB_PROXY в неверном формате: нужен http://user:pass@host:port\")
        return None
    proxy_user, proxy_pass, proxy_host, proxy_port = proxy_match.groups()

    # Загружаем cookies
    cookies = None
    try:
        with open(os.path.join(os.path.dirname(__file__), \"src\", \"fb_cookies.json\")) as f:
            raw = json.load(f)
        cookies = [
            {"name": c["name"], "value": c["value"], "domain": c.get("domain", ".facebook.com")}
            for c in raw if "name" in c and "value" in c
        ]
        logger.debug(f\"[{client_name}] Загружено {len(cookies)} FB cookies\")
    except Exception as e:
        logger.debug(f\"[{client_name}] cookies не загружены: {e}\")

    SyncPlaywright = _fb_playwright()

    try:
        with SyncPlaywright() as p:
            browser = p.chromium.launch(
                headless=True,
                proxy={
                    'server': f'http://{proxy_host}:{proxy_port}',
                    'username': proxy_user,
                    'password': proxy_pass,
                },
                args=['--disable-blink-features=AutomationControlled']
            )
            ctx = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36'
            )

            if cookies:
                ctx.add_cookies(cookies)

            page = ctx.new_page()

            # Блокируем тяжёлые ресурсы
            page.route("**/*", lambda route: route.abort()
                if route.request.resource_type in ("image", "font", "media")
                else route.continue_())

            page.goto(clean_url, timeout=60000, wait_until='commit')
            page.wait_for_load_state('domcontentloaded', timeout=60000)
            page.wait_for_timeout(3000)

            # 1. Пробуем JSON-поля в HTML (срабатывает, когда FB встраивает данные)
            html = page.evaluate("() => document.documentElement.outerHTML")
            for pat in [
                r'\"follower_count\"\\s*:\\s*(\\d+)',
                r'\"page_fans_count\"\\s*:\\s*(\\d+)',
                r'\"followers_count\"\\s*:\\s*(\\d+)',
                r'\"fan_count\"\\s*:\\s*(\\d+)',
            ]:
                m = re.search(pat, html)
                if m:
                    count = int(m.group(1))
                    FB_CACHE[url] = count
                    logger.info(f\"[{client_name}] Facebook: {count} подписчиков (JSON)\")
                    browser.close()
                    return count

            # 2. Пробуем innerText для "N — подписчики"
            text = page.inner_text('body')
            text_clean = text.replace('\\u00a0', ' ')
            browser.close()

            # Логин-волл
            if 'Этот контент сейчас недоступен' in text_clean or 'Выполните вход' in text_clean:
                logger.info(f\"[{client_name}] Facebook: приватный профиль\")
                FB_CACHE[url] = None
                return None

            for line in text_clean.split('\\n'):
                line = line.strip()
                if not line:
                    continue
                m = re.search(r'(\\d+[\\d ,.]*(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*подписчик', line, re.I)
                if not m:
                    m = re.search(r'(\\d+[\\d ,.]*(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*follower', line, re.I)
                if m:
                    count = _fb_parse_count(m.group(1))
                    FB_CACHE[url] = count
                    logger.info(f\"[{client_name}] Facebook: {count} подписчиков (innerText)\")
                    return count

            logger.debug(f\"[{client_name}] Facebook: нет подписчиков в тексте\")
            FB_CACHE[url] = None
            return None

    except Exception as e:
        logger.warning(f\"[{client_name}] Playwright error: {str(e)[:150]}\")
        FB_CACHE[url] = None
        return None"""

if old_func in content:
    content = content.replace(old_func, new_func)
    print("✅ FB функция заменена!")
else:
    print("❌ Старая функция не найдена — проверяю точный текст...")
    # Debug: show what's actually at that line
    idx = content.find("def facebook_followers")
    if idx >= 0:
        print(f"Found at index {idx}")
        print(repr(content[idx:idx+500]))

# Also need to add `import os` at the top if not present
if "import os" not in content[:100]:
    content = content.replace(
        'from __future__ import annotations',
        'from __future__ import annotations\nimport os'
    )
    print("✅ Добавлен import os")

# Fix _fb_parse_count to handle "тыс" properly
# Find _fb_parse_count
old_parse = """def _fb_parse_count(raw: str) -> int:
    \"\"\"Парсит число вроде '1 234', '1,5', '7.4K', '1.2тыс' → int.\"\"\"
    raw = raw.strip().replace('\\u00a0', '')

    # Удаляем пробелы (разделители тысяч)
    raw = raw.replace(' ', '')

    # Меняем запятую на точку (европейский десятичный разделитель)
    raw = raw.replace(',', '.')

    # Английская K / k
    k = False
    if raw.upper().endswith('K'):
        k = True
        raw = raw[:-1]

    # Русская тыс / тыс.
    t = False
    raw = raw.replace('\\u00a0', '')
    if raw.endswith('тыс') or raw.endswith('тыс.'):
        t = True
        raw = raw.replace('тыс', '').replace('.', '').strip()

    try:
        v = float(raw)
    except ValueError:
        return 0

    if k:
        v *= 1000
    if t:
        v *= 1000
    return int(v)"""

new_parse = """def _fb_parse_count(raw: str) -> int:
    \"\"\"Парсит число вроде '1 234', '1,5 тыс', '7,4K', '7.4K' → int.\"\"\"
    raw = raw.strip().replace('\\u00a0', '')

    # Английская K / k
    k = False
    r = raw.upper()
    if r.endswith('K'):
        k = True
        raw = raw[:-1].strip()

    # Русская тыс / тыс.
    t = False
    if 'тыс' in raw:
        t = True
        raw = raw.replace('тыс', '').replace('.', '').strip()

    # Удаляем пробелы (разделители тысяч)
    raw = raw.replace(' ', '')

    # Меняем запятую на точку (европейский десятичный разделитель)
    raw = raw.replace(',', '.')

    try:
        v = float(raw)
    except ValueError:
        return 0

    if k:
        v *= 1000
    if t:
        v *= 1000
    return int(v)"""

if old_parse in content:
    content = content.replace(old_parse, new_parse)
    print("✅ _fb_parse_count исправлена!")
else:
    print("❌ _fb_parse_count не найдена")
    # Debug
    idx = content.find("def _fb_parse_count")
    if idx >= 0:
        print(f"Found at index {idx}")
        print(content[idx:idx+400])

with open("native.py", "w") as f:
    f.write(content)

import py_compile
py_compile.compile("native.py", doraise=True)
print("✅ Syntax OK")
