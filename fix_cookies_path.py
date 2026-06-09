"""Fix cookies format: add path"""
with open("native.py", "r") as f:
    content = f.read()

old = '"name": c["name"], "value": c["value"], "domain": c.get("domain", ".facebook.com")}'
new = '"name": c["name"], "value": c["value"], "domain": c.get("domain", ".facebook.com"), "path": c.get("path", "/")}'

if old in content:
    content = content.replace(old, new)
    with open("native.py", "w") as f:
        f.write(content)
    print("✅ Fixed cookies domain+path")
else:
    print("❌ Not found")
    idx = content.find('"name": c["name"]')
    if idx >= 0:
        print(repr(content[idx:idx+120]))

import py_compile
py_compile.compile("native.py", doraise=True)
print("✅ Syntax OK")
