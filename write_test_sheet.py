#!/usr/bin/env python3
"""Write clean today's data to 'тест' sheet."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from collections import OrderedDict

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

# Read all data
res = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute()
rows = res.get("values", [])

TODAY = "2026-05-27"
SKIP_PLATFORMS = set()  # keep everything

# Collect today's rows grouped by (project, platform)
# For ДенисСамара and AI Factroy with Instagram: keep both values
# For everything else: keep unique values per project+platform
today_data = {}  # (name, platform) -> list of values (keep order)

MULTI_VAL = {("ДенисСамара", "Instagram"), ("AI Factroy", "Instagram")}

for r in rows[1:]:
    if len(r) >= 4 and TODAY in r[0]:
        date = r[0].strip()
        name = r[1].strip()
        platform = r[2].strip()
        value = r[3].strip()
        
        key = (name, platform)
        if key not in today_data:
            today_data[key] = []
        if value not in today_data[key]:
            today_data[key].append(value)

# Build output rows
output_rows = [["Дата", "Клиент", "Площадка", "Подписчиков"]]
for (name, platform), values in sorted(today_data.items()):
    for val in values:
        output_rows.append([TODAY, name, platform, val])

print(f"Today entries: {len(output_rows)-1} (unique project+platform combinations)")
print(f"\nBreakdown by platform:")
from collections import Counter
plat_count = Counter()
for (name, plat), vals in today_data.items():
    plat_count[plat] += len(vals)
for plat, cnt in sorted(plat_count.items(), key=lambda x: -x[1]):
    print(f"  {plat:20s}: {cnt}")

print(f"\nAll rows to write:")
for row in output_rows:
    print(f"  {row}")

# Write to 'тест' tab
# First clear it, then write
svc.spreadsheets().values().clear(spreadsheetId=SID, range="тест!A:D", body={}).execute()
svc.spreadsheets().values().update(
    spreadsheetId=SID, range="тест!A:D",
    valueInputOption="USER_ENTERED",
    body={"values": output_rows}
).execute()
print(f"\n✅ Written {len(output_rows)} rows to 'тест' (incl. header)")
