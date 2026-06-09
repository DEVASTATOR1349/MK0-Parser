"""Fix native.py: remove old structural patterns, keep innerText fallback."""
with open("src/native.py", "r") as f:
    lines = f.readlines()

# Find and remove the old structural patterns block
target_start = None
target_end = None
for i, line in enumerate(lines):
    s = line.strip()
    if s == '# 1. Структурный: "N — подписчики" (текст)':
        target_start = i
        print(f"Found '# 1.' at line {i+1}")
    if target_start is not None and s == '# 2. JSON-поля':
        target_end = i  # Keep this line
        print(f"Found '# 2.' at line {i+1}")
        break

if target_start is not None and target_end is not None:
    new_lines = lines[:target_start] + lines[target_end:]
    with open("src/native.py", "w") as f:
        f.writelines(new_lines)
    print(f"Removed lines {target_start+1} to {target_end}")
else:
    print(f"Not found: start={target_start}, end={target_end}")

import py_compile
py_compile.compile("src/native.py", doraise=True)
print("Syntax OK")

with open("src/native.py") as f:
    for i, l in enumerate(f, 1):
        if 435 <= i <= 495:
            print(f"{i}: {l.rstrip()}")
