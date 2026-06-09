"""Замена FB функции в native.py на новую версию с куками."""
import re, json

with open("/root/Apify-test-Parcer/src/native.py", "r") as f:
    content = f.read()

start = content.find("def facebook_followers(url: str, client_name: str) -> int | None:")
if start == -1:
    print("ERROR: function not found")
    exit(1)

end = content.find("\n# ──────────────────────────────────────────────────\n# Pinterest", start)
if end == -1:
    end = content.find("\n\ndef ", start + 50)
    if end == -1:
        end = len(content)

new_func = '''def facebook_followers(url: str, client_name: str) -> int | None:
    """Facebook: Playwright + cookies + прокси → парсинг HTML."""
    if url in FB_CACHE:
        return FB_CACHE[url]

    if not FB_PROXY:
        logger.warning(f"[{client_name}] FB_PROXY не задан, пропускаю Facebook")
        return None

    clean_url = url.split("&mibextid")[0].split("?mibextid")[0].split("&sk=")[0]
    clean_url = clean_url.split("&rdid=")[0].split("&share_url=")[0].rstrip("?")

    proxy_match = re.match(r"https?://([^:]+):([^@]+)@([^:]+):(\\d+)", FB_PROXY)
    if not proxy_match:
        logger.error(f"[{client_name}] FB_PROXY в неверном формате: нужен http://user:pass@host:port")
        return None
    proxy_user, proxy_pass, proxy_host, proxy_port = proxy_match.groups()

    # Загружаем куки
    cookies_path = Path(__file__).parent / "fb_cookies.json"
    cookies = []
    if cookies_path.exists():
        with open(cookies_path) as f:
            raw = json.load(f)
        for c in raw:
            if "facebook.com" not in c.get("domain", "") and "fb.com" not in c.get("domain", ""):
                continue
            ss = c.get("sameSite", "")
            if ss == "no_restriction": ss = "None"
            elif ss == "lax": ss = "Lax"
            elif ss == "strict": ss = "Strict"
            elif ss not in ("Lax", "Strict", "None"): ss = None
            cookie = {"name": c["name"], "value": c["value"],
                      "domain": c.get("domain", ".facebook.com"), "path": c.get("path", "/"),
                      "secure": c.get("secure", False), "httpOnly": c.get("httpOnly", False)}
            if ss: cookie["sameSite"] = ss
            if c.get("expirationDate"): cookie["expires"] = int(c["expirationDate"])
            cookies.append(cookie)
        logger.info(f"[{client_name}] Загружено {len(cookies)} FB-кук")
    else:
        logger.warning(f"[{client_name}] Нет fb_cookies.json — Facebook без авторизации")

    SyncPlaywright = _fb_playwright()

    try:
        with SyncPlaywright() as p:
            browser = p.chromium.launch(
                headless=True,
                proxy={
                    "server": f"http://{proxy_host}:{proxy_port}",
                    "username": proxy_user,
                    "password": proxy_pass,
                },
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
            )
            ctx = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/134.0.0.0 Safari/537.36",
                viewport={"width": 1366, "height": 768}, locale="ru-RU",
            )

            if cookies:
                ctx.add_cookies(cookies)

            page = ctx.new_page()

            # Блокируем тяжёлые ресурсы
            page.route("**/*", lambda route: route.abort()
                if route.request.resource_type in ("image", "font", "media", "stylesheet", "other")
                else route.continue_())

            page.goto(clean_url, timeout=60000, wait_until="commit")
            page.wait_for_load_state("domcontentloaded", timeout=60000)
            page.wait_for_timeout(2000)

            html = page.evaluate("() => document.documentElement.outerHTML")
            browser.close()

            # Проверяем ошибки
            if re.search(r"<title[^>]*>(?:Error|\u041e\u0448\u0438\u0431\u043a\u0430)</title>", html):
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
                r"([\\d ,.]+)\\s*(?:тыс\\.?)?\\s*[\\u2014\\u2013-]\\s*подписчик",
                r"подписчик[^<]*>([\\d ,.]+)",
                r"([\\d ,.]+)\\s*(?:тыс\\.?)?\\s*[\\u2014\\u2013-]\\s*follower",
            ]:
                m = re.search(pat, text, re.I)
                if m:
                    count = _fb_parse_count(m.group(1))
                    FB_CACHE[url] = count
                    return count

            # 2. JSON-поля
            for pat in [
                r"\\"follower_count\\"\\s*:\\s*(\\d+)",
                r"\\"page_fans_count\\"\\s*:\\s*(\\d+)",
                r"\\"followers_count\\"\\s*:\\s*(\\d+)",
                r"\\"fan_count\\"\\s*:\\s*(\\d+)",
            ]:
                m = re.search(pat, text, re.I)
                if m:
                    count = int(m.group(1))
                    FB_CACHE[url] = count
                    return count

            logger.info(f"[{client_name}] Facebook: не удалось определить подписчиков")
            FB_CACHE[url] = None
            return None

    except Exception as e:
        logger.warning(f"[{client_name}] Playwright error: {str(e)[:150]}")
        FB_CACHE[url] = None
        return None


'''

content = content[:start] + new_func + content[end:]

with open("/root/Apify-test-Parcer/src/native.py", "w") as f:
    f.write(content)

import py_compile
try:
    py_compile.compile("/root/Apify-test-Parcer/src/native.py", doraise=True)
    print("✅ Синтаксис OK")
except py_compile.PyCompileError as e:
    print(f"❌ Ошибка: {e}")
