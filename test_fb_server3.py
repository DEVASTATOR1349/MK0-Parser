"""Минимальный тест FB на удалённом сервере."""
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
              "domain": c.get("domain", ".facebook.com"), "path": "/",
              "secure": True, "httpOnly": c.get("httpOnly", False)}
    if ss: cookie["sameSite"] = ss
    cookies.append(cookie)

from playwright.sync_api import sync_playwright

t0 = time.time()
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        proxy={"server": f"http://{proxy_host}:{proxy_port}",
               "username": proxy_user, "password": proxy_pass},
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
    )
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/134.0.0.0",
        viewport={"width": 1366, "height": 768}, locale="ru-RU",
    )
    ctx.add_cookies(cookies)
    page = ctx.new_page()

    # Блокируем только image/font/media
    page.route("**/*", lambda route: route.abort()
        if route.request.resource_type in ("image", "font", "media")
        else route.continue_())

    print(f"1. Init: {time.time()-t0:.1f}s")
    resp = page.goto("https://www.facebook.com/profile.php?id=61590307941723",
                      timeout=60000, wait_until="commit")
    print(f"2. Goto commit: {time.time()-t0:.1f}s, status: {resp.status}")

    try:
        page.wait_for_load_state("domcontentloaded", timeout=30000)
        print(f"3. DOMContentLoaded: {time.time()-t0:.1f}s")
    except:
        print(f"3. DOMContentLoaded timeout: {time.time()-t0:.1f}s")
    time.sleep(1)
    try:
        html = page.evaluate("() => document.documentElement.outerHTML")
        print(f"3. HTML: {len(html)} bytes, {time.time()-t0:.1f}s")
        m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
        print(f"   Title: {m.group(1)[:60] if m else 'N/A'}")

        for pat_name, pat in [
            ("follower_count", r'"follower_count"\s*:\s*(\d+)'),
            ("page_fans_count", r'"page_fans_count"\s*:\s*(\d+)'),
            ("text подписчик", r'([\d ,.]+)\s*(?:тыс\.?)?\s*[—–-]\s*подписчик'),
        ]:
            m2 = re.search(pat, html)
            if m2:
                print(f"   ✅ {pat_name}: {m2.group(1)}")

        if not re.search(r"подписчик", html, re.I):
            print("   ❌ нет 'подписчик', ищу body.textContent...")
            text = page.evaluate("() => document.body.textContent")
            for w in ["подписчик", "follower"]:
                idx = text.find(w)
                if idx > 0:
                    print(f"   Found '{w}' in text: ...{text[max(0,idx-60):idx+80]}...")

    except Exception as e:
        print(f"3. Error: {str(e)[:80]}")

    browser.close()
    print(f"Total: {time.time()-t0:.1f}s")
