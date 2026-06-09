"""Тест FB на сервере — sleep 10s после commit."""
import sys, json, re, time
sys.path.insert(0, "src")

FB_PROXY = "http://3Hv40b:h41sTP@154.30.136.148:8000"
pm = re.match(r"https?://([^:]+):([^@]+)@([^:]+):(\d+)", FB_PROXY)
proxy_user, proxy_pass, proxy_host, proxy_port = pm.groups()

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
              "domain": ".facebook.com", "path": "/",
              "secure": True, "httpOnly": c.get("httpOnly", False)}
    if ss: cookie["sameSite"] = ss
    cookies.append(cookie)

from playwright.sync_api import sync_playwright

for name, pid in [
    ("Номос", "61590307941723"),
    ("ВсеСвои", "61578452001831"),
]:
    print(f"\n=== {name} ===")
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            proxy={"server": f"http://{proxy_host}:{proxy_port}",
                   "username": proxy_user, "password": proxy_pass},
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox",
                  "--disable-gpu", "--disable-dev-shm-usage"]
        )
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/134.0.0.0",
            viewport={"width": 1366, "height": 768}, locale="ru-RU",
        )
        ctx.add_cookies(cookies)
        page = ctx.new_page()

        url = f"https://www.facebook.com/profile.php?id={pid}"
        resp = page.goto(url, timeout=60000, wait_until="commit")
        print(f"  Goto commit: {time.time()-t0:.1f}s")

        time.sleep(10)
        print(f"  After 10s: {time.time()-t0:.1f}s")

        try:
            html = page.evaluate("() => document.documentElement.outerHTML")
            print(f"  HTML: {len(html)} bytes")
            tm = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
            print(f"  Title: {tm.group(1)[:60] if tm else 'N/A'}")

            for pp, name2 in [
                (r'"follower_count"\s*:\s*(\d+)', "follower_count"),
                (r'"page_fans_count"\s*:\s*(\d+)', "page_fans_count"),
                (r'([\d ,.]+)\s*(?:тыс\.?)?\s*[—–-]\s*подписчик', "text"),
            ]:
                m2 = re.search(pp, html)
                if m2:
                    print(f"  ✅ {name2}: {m2.group(1)}")
                    break
            else:
                print("  ❌ Поле не найдено в HTML")
        except Exception as e:
            print(f"  Error: {str(e)[:80]}")

        browser.close()
        print(f"  Total: {time.time()-t0:.1f}s")
