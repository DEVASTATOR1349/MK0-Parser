"""Тест FB с правильной блокировкой (не блокируем скрипты)."""
import sys, json, re, time
sys.path.insert(0, "src")

FB_PROXY = "http://3Hv40b:h41sTP@154.30.136.148:8000"
proxy_match = re.match(r"https?://([^:]+):([^@]+)@([^:]+):(\d+)", FB_PROXY)
proxy_user, proxy_pass, proxy_host, proxy_port = proxy_match.groups()

with open("src/fb_cookies.json") as f:
    raw = json.load(f)
cookies = []
for c in raw:
    if "facebook.com" not in c.get("domain", ""): continue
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

from playwright.sync_api import sync_playwright

for name, pid in [
    ("Номос", "61590307941723"),
    ("ВсеСвои", "61578452001831"),
]:
    print(f"\n{'='*50}")
    print(f"=== {name} ===")
    print(f"{'='*50}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            proxy={"server": f"http://{proxy_host}:{proxy_port}",
                   "username": proxy_user, "password": proxy_pass},
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox", "--disable-gpu"]
        )
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/134.0.0.0 Safari/537.36",
            viewport={"width": 1366, "height": 768}, locale="ru-RU",
        )
        ctx.add_cookies(cookies)
        page = ctx.new_page()

        # Блокируем ТОЛЬКО image/font/media
        page.route("**/*", lambda route: route.abort()
            if route.request.resource_type in ("image", "font", "media")
            else route.continue_())

        t0 = time.time()
        url = f"https://www.facebook.com/profile.php?id={pid}"
        resp = page.goto(url, timeout=60000, wait_until="commit")
        print(f"Status: {resp.status}, {time.time()-t0:.1f}s")

        try:
            page.wait_for_load_state("domcontentloaded", timeout=30000)
        except Exception:
            print("  domcontentloaded timeout")
        # Доп. пауза для отрисовки JS
        time.sleep(3)

        load_time = time.time() - t0
        print(f"Loaded: {load_time:.1f}s")

        # 1. Body text
        try:
            text = page.evaluate("() => document.body.innerText")
            lines = [l.strip() for l in text.split("\n") if l.strip() and len(l.strip()) > 3]
            for l in lines:
                if any(w in l.lower() for w in ["подписчик", "follower", "друз"]):
                    print(f"  TEXT: {l[:120]}")
        except Exception as e:
            print(f"  body.innerText error: {e}")

        # 2. HTML
        try:
            html = page.evaluate("() => document.documentElement.outerHTML")
            # follower_count JSON
            for pat in [
                r'"follower_count"\s*:\s*(\d+)',
                r'"page_fans_count"\s*:\s*(\d+)',
            ]:
                m = re.search(pat, html, re.I)
                if m:
                    print(f"  JSON: {pat[:35]} -> {m.group(1)}")

            # text подписчик
            m = re.search(r'([\d ,.]+)\s*(?:тыс\.?)?\s*[—–-]\s*подписчик', html)
            if m:
                print(f"  TEXT COUNT: {m.group(1)}")

        except Exception as e:
            print(f"  outerHTML error: {e}")

        browser.close()
        print(f"Total: {time.time()-t0:.1f}s")
