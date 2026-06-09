import re

with open("src/native.py", "r") as f:
    content = f.read()

# Fix: capture тыc into group 1
old1 = r"([\d ,.]+)\s*(?:тыс\.?)?\s*[\u2014\u2013-]\s*подписчик"
new1 = r"([\d ,.]+(?:\s*тыс\.?)?)\s*[\u2014\u2013-]\s*подписчик"
count1 = content.count(old1)
print(f"Pattern 1 found: {count1}")
content = content.replace(old1, new1)

old2 = r"([\d ,.]+)\s*(?:тыс\.?)?\s*[\u2014\u2013-]\s*follower"
new2 = r"([\d ,.]+(?:\s*тыс\.?)?)\s*[\u2014\u2013-]\s*follower"
count2 = content.count(old2)
print(f"Pattern 2 found: {count2}")
content = content.replace(old2, new2)

with open("src/native.py", "w") as f:
    f.write(content)

import py_compile
py_compile.compile("src/native.py", doraise=True)
print("Syntax OK")

# Show the fixed lines
with open("src/native.py") as f:
    for i, line in enumerate(f, 1):
        if 448 <= i <= 452:
            print(f"Line {i}: {line.rstrip()}")
