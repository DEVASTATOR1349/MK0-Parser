"""Глубокий поиск follower данных в FB HTML."""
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
        viewport={"width": 1366, "height": 768}, locale="ru-RU",
    )
    ctx.add_cookies(cookies)
    page = ctx.new_page()

    page.route("**/*", lambda route: route.abort()
        if route.request.resource_type in ("image", "font", "media")
        else route.continue_())

    page.goto("https://www.facebook.com/profile.php?id=61590307941723",
              timeout=60000, wait_until="commit")
    page.wait_for_load_state("domcontentloaded", timeout=45000)
    page.wait_for_timeout(5000)

    t0 = time.time()

    # 1. Ищем любые упоминания follower в HTML через regex
    html = page.evaluate("() => document.documentElement.outerHTML")

    print("=== Поиск 'follower' в HTML ===")
    for m2 in re.finditer(r".{0,100}(?:[Ff]ollower|подписчик)[^<]{0,100}", html):
        print(f"  ...{m2.group().strip()[:200]}...")
        print()

    # 2. Смотрим meta-теги
    print("\n=== Meta ===")
    metas = page.evaluate("""() => {
        const metas = document.querySelectorAll('meta[property], meta[name]');
        return Array.from(metas).map(m => ({
            property: m.getAttribute('property') || m.getAttribute('name'),
            content: m.getAttribute('content')
        }));
    }""")
    for mt in metas:
        if mt.get("content") and any(w in str(mt).lower() for w in ["follower", "подпис", "friend"]):
            print(f"  {mt}")

    # 3. JSON-LD
    print("\n=== JSON-LD ===")
    jld = page.evaluate("""() => {
        const els = document.querySelectorAll('script[type="application/ld+json"]');
        return Array.from(els).map(el => el.textContent);
    }""")
    for j in jld:
        if "follower" in j.lower():
            print(f"  {j[:500]}")

    # 4. Проверим видимый текст (может быть загружен позже)
    print("\n=== Видимый текст ===")
    text = page.evaluate("""() => {
        const spans = document.querySelectorAll('span, div, a');
        return Array.from(spans).map(s => s.innerText).filter(t => t && (
            t.toLowerCase().includes('подписчик') ||
            t.toLowerCase().includes('follower')
        ));
    }""")
    for t in text[:10]:
        print(f"  [{t[:100]}]")

    # 5. Смотрим data-атрибуты у profile-блоков
    print("\n=== Profile data attributes ===")
    profile_data = page.evaluate("""() => {
        const result = {};
        const all = document.querySelectorAll('[data-pagelet], [data-gt], [data-testid]');
        for (const el of all) {
            const id = el.getAttribute('data-pagelet') || el.getAttribute('data-testid') || '';
            if (id.toLowerCase().includes('profile') || id.toLowerCase().includes('follow')) {
                result[id] = el.outerHTML.substring(0, 300);
            }
        }
        return result;
    }""")
    for k, v in profile_data.items():
        print(f"  {k}: {v[:200]}")
        print()

    browser.close()
    print(f"\nTotal: {time.time()-t0:.1f}s")
