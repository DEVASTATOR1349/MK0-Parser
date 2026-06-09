"""Дебаг FB — что приходит в HTML на удалённом сервере."""
import sys, json, re, time
sys.path.insert(0, "src")

from playwright.sync_api import sync_playwright

FB_PROXY = "http://3Hv40b:h41sTP@154.30.136.148:8000"
m = re.match(r"https?://([^:]+):([^@]+)@([^:]+):(\d+)", FB_PROXY)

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

for name, pid in [
    ("Номос", "61590307941723"),
    ("ВсеСвои", "61578452001831"),
]:
    print(f"\n=== {name} ===")
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            proxy={"server": f"http://{m.group(3)}:{m.group(4)}",
                   "username": m.group(1), "password": m.group(2)},
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
        )
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/134.0.0.0",
            viewport={"width": 1366, "height": 768}, locale="ru-RU",
        )
        ctx.add_cookies(cookies)
        page = ctx.new_page()

        page.route("**/*", lambda route: route.abort()
            if route.request.resource_type in ("image", "font", "media")
            else route.continue_())

        page.goto(f"https://www.facebook.com/profile.php?id={pid}",
                  timeout=60000, wait_until="commit")
        page.wait_for_load_state("domcontentloaded", timeout=45000)
        page.wait_for_timeout(3000)

        html = page.evaluate("() => document.documentElement.outerHTML")
        browser.close()

        print(f"  Total: {time.time()-t0:.1f}s")
        print(f"  HTML: {len(html)} bytes")

        tm = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
        print(f"  Title: {tm.group(1)[:80] if tm else 'N/A'}")

        # follower_count JSON
        mc = list(re.finditer(r"follower_count", html))
        print(f"  follower_count вхождений: {len(mc)}")
        if mc:
            for m2 in mc[:3]:
                pos = m2.start()
                print(f"    pos {pos}: ...{html[max(0,pos-30):pos+50]}...")

        # page_fans_count
        mp = list(re.finditer(r"page_fans_count", html))
        print(f"  page_fans_count вхождений: {len(mp)}")
        if mp:
            print(f"    => {html[mp[0].start():mp[0].start()+30]}")

        # count
        count_matches = list(re.finditer(r'"count"\s*:\s*(\d+)', html))
        print(f"  'count': полей: {len(count_matches)}")
        for m3 in count_matches[:5]:
            print(f"    pos {m3.start()}: {m3.group()}")

        # подписчик в тексте
        try:
            text = page.evaluate("() => document.body.innerText")
            for line in text.split("\n"):
                line = line.strip()
                if not line: continue
                if any(w in line.lower() for w in ["подписчик", "follower", "друг", "друзья"]):
                    print(f"  BODY: {line[:120]}")
        except Exception as e:
            print(f"  BODY error: {e}")
