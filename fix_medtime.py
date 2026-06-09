#!/usr/bin/env python3
"""Find the correct Instagram profile for Медтайм."""
import requests, re, json

r = requests.get("https://www.instagram.com/reel/DXohZCSCKXA/", 
    headers={"User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 Chrome/134.0.0.0 Mobile Safari/537.36"},
    timeout=15)

text = r.text
print(f"Status: {r.status_code}")
print(f"Final URL: {r.url}")

# Search for owner username
owners = re.findall(r'"owner"\s*:\s*{"username"\s*:\s*"([^"]+)"', text)
print(f"Owners from JSON: {owners}")

owners2 = re.findall(r'"username":"([^"]+)"', text)
print(f"All usernames found: {owners2[:10]}")

# Check for common patterns
for word in ["medtime", "medplus", "med", "clinic", "medtime.clinic"]:
    positions = [i for i in range(len(text)) if text[i:i+len(word)].lower() == word.lower()]
    context = [text[max(0,p-50):p+len(word)+50] for p in positions[:3]]
    for ctx in context:
        clean = ctx.replace("\\n", " ").replace("\\", "").replace('"', '"')
        print(f"  ...{clean}...")
