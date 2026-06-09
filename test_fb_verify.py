"""Проверка показаний ВсеСвои — точный парсинг."""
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

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        proxy={"server": f"http://{m.group(3)}:{m.group(4)}",
               "username": m.group(1), "password": m.group(2)},
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
    )
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/134.0.0.0",
        viewport={"width": 1920, "height": 1080}, locale="ru-RU",
    )
    ctx.add_cookies(cookies)
    page = ctx.new_page()
    page.route("**/*", lambda route: route.abort()
        if route.request.resource_type in ("image", "font", "media")
        else route.continue_())

    page.goto("https://www.facebook.com/profile.php?id=61578452001831",
              timeout=60000, wait_until="commit")
    page.wait_for_load_state("domcontentloaded", timeout=45000)
    page.wait_for_timeout(3000)

    text = page.evaluate("() => document.body.innerText")
    browser.close()

    # Покажем все строки с цифрами и подписчик/follower
    print("=== ВсеСвои — строки с подписчиками ===")
    for line in text.split("\n"):
        line = line.strip().replace("\u00a0", " ")
        if not line: continue
        if any(w in line.lower() for w in ["подписчик", "follower", "друг", "друзья"]):
            print(repr(line))
    
    # Все числа с "—"
    print("\n=== Строки с '—' и цифрами ===")
    for line in text.split("\n"):
        line = line.strip().replace("\u00a0", " ")
        if not line or not re.search(r"\d\s*[—–-]", line): continue
        print(repr(line))
