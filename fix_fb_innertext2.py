"""Fix native.py: use innerText for FB parsing."""
with open("src/native.py", "r") as f:
    content = f.read()

# 1. Add inner_text evaluate after outerHTML
old1 = '            html = page.evaluate("() => document.documentElement.outerHTML")\n            browser.close()'
new1 = '            html = page.evaluate("() => document.documentElement.outerHTML")\n            inner_text = page.evaluate("() => document.body.innerText")\n            browser.close()'
content = content.replace(old1, new1)

# 2. Remove old structural patterns, keep JSON search, add innerText fallback
old2 = '''            # 1. Структурный: "N — подписчики" (текст)
            for pat in [
                r"([\d ,.]+(?:\s*тыс\.?)?)\s*[\u2014\u2013-]\s*подписчик",
                r"подписчик[^<]*>([\d ,.]+)",
                r"([\d ,.]+(?:\s*тыс\.?)?)\s*[\u2014\u2013-]\s*follower",
            ]:
                m = re.search(pat, text, re.I)
                if m:
                    count = _fb_parse_count(m.group(1))
                    FB_CACHE[url] = count
                    return count

            # 2. JSON-поля'''

new2 = '''            # 1. JSON-поля (работают в raw HTML)'''

content = content.replace(old2, new2)

# 3. Add innerText fallback after JSON search
old3 = '''            logger.info(f"[{client_name}] Facebook: не удалось определить подписчиков")
            FB_CACHE[url] = None
            return None'''

new3 = '''            # 2. innerText для "N — подписчики"
            inner_clean = inner_text.replace("\\u00a0", " ")
            for line_t in inner_clean.split("\\n"):
                line_t = line_t.strip()
                if not line_t:
                    continue
                for pat in [
                    r"(\\d+[\\d ,.]*(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*подписчик",
                    r"(\\d+[\\d ,.]*(?:\\s*тыс\\.?)?)\\s*[\\u2014\\u2013-]\\s*follower",
                ]:
                    m = re.search(pat, line_t, re.I)
                    if m:
                        count = _fb_parse_count(m.group(1))
                        FB_CACHE[url] = count
                        logger.info(f"[{client_name}] Facebook: {count} подписчиков (через innerText)")
                        return count

            logger.info(f"[{client_name}] Facebook: не удалось определить подписчиков")
            FB_CACHE[url] = None
            return None'''

content = content.replace(old3, new3)

with open("src/native.py", "w") as f:
    f.write(content)

import py_compile
py_compile.compile("src/native.py", doraise=True)
print("Syntax OK")

# Show the modified section
with open("src/native.py") as f:
    for i, l in enumerate(f, 1):
        if 430 <= i <= 490:
            print(f"{i}: {l.rstrip()}")
