"""Быстрый тест Facebook Playwright на сервере."""
import sys, os, json, re, time
sys.path.insert(0, "src")

FB_PROXY = os.environ.get("FB_PROXY", "http://3Hv40b:h41sTP@154.30.136.148:8000")

proxy_match = re.match(r"https?://([^:]+):([^@]+)@([^:]+):(\d+)", FB_PROXY)
proxy_user, proxy_pass, proxy_host, proxy_port = proxy_match.groups()

# Загружаем куки
with open("src/fb_cookies.json") as f:
    raw = json.load(f)

cookies = []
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

user_ids = [c["value"] for c in cookies if c["name"] == "c_user"]
print(f"Cookies: {len(cookies)}, user_id: {user_ids}")

from playwright.sync_api import sync_playwright

t0 = time.time()
with sync_playwright() as p:
    print(f"Playwright init: {time.time()-t0:.1f}s")

    browser = p.chromium.launch(
        headless=True,
        proxy={"server": f"http://{proxy_host}:{proxy_port}", "username": proxy_user, "password": proxy_pass},
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox", "--disable-gpu"]
    )
    print(f"Browser launch: {time.time()-t0:.1f}s")

    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/134.0.0.0 Safari/537.36",
        viewport={"width": 1366, "height": 768}, locale="ru-RU",
    )
    ctx.add_cookies(cookies)
    page = ctx.new_page()

    page.route("**/*", lambda route: route.abort()
        if route.request.resource_type in ("image", "font", "media", "stylesheet", "script", "xhr", "fetch", "other")
        else route.continue_())

    print("Navigating...")
    t1 = time.time()
    resp = page.goto("https://www.facebook.com/profile.php?id=61590307941723", timeout=60000, wait_until="commit")
    print(f"Goto: {time.time()-t1:.1f}s, status: {resp.status}, url: {page.url[:60]}")

    try:
        page.wait_for_load_state("domcontentloaded", timeout=30000)
    except Exception:
        print("  domcontentloaded timeout")

    print(f"Load: {time.time()-t1:.1f}s")

    try:
        html = page.evaluate("() => document.documentElement.outerHTML")
        print(f"HTML: {len(html)} bytes")
        m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
        print(f"Title: {m.group(1)[:60] if m else 'N/A'}")
        for word in ["подписчик", "follower"]:
            idx = html.find(word)
            if idx > 0:
                print(f"  Found '{word}' at pos {idx}")
                print(f"  ...{html[max(0,idx-80):idx+100]}...")
    except Exception as e:
        print(f"Error getting HTML: {e}")

    browser.close()
    print(f"Total: {time.time()-t0:.1f}s")
