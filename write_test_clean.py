#!/usr/bin/env python3
"""Write CLEAN today's data to 'тест' - no duplicates, latest values only."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from collections import OrderedDict

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

res = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute()
rows = res.get("values", [])

TODAY = "2026-05-27"

# Multi-account projects: keep last 2 distinct values
MULTI_VAL = {("ДенисСамара", "Instagram"), ("AI Factroy", "Instagram")}

# Collect all today's values by (name, platform)
from collections import defaultdict
today_by_key = defaultdict(list)

for r in rows[1:]:
    if len(r) >= 4 and TODAY in r[0]:
        name = r[1].strip()
        platform = r[2].strip()
        value = r[3].strip()
        today_by_key[(name, platform)].append(value)

# Dedup: keep last N distinct values
output = []
for (name, platform), values in sorted(today_by_key.items()):
    # Get unique values preserving order
    seen = []
    for v in reversed(values):  # from last to first
        if v not in seen:
            seen.append(v)
    seen.reverse()  # restore chronological order
    
    max_keep = 2 if (name, platform) in MULTI_VAL else 1
    kept = seen[-max_keep:] if len(seen) > max_keep else seen
    
    for v in kept:
        output.append([TODAY, name, platform, v])

# Header
output_rows = [["Дата", "Клиент", "Площадка", "Подписчиков"]] + output

print(f"Clean entries: {len(output)} (from {sum(len(v) for v in today_by_key.values())} raw)")
print(f"\nAll {len(output)} rows:")
for row in output:
    print(f"  {row}")

# Write
svc.spreadsheets().values().clear(spreadsheetId=SID, range="тест!A:D", body={}).execute()
svc.spreadsheets().values().update(
    spreadsheetId=SID, range="тест!A:D",
    valueInputOption="USER_ENTERED",
    body={"values": output_rows}
).execute()
print(f"\n✅ Written {len(output_rows)} rows to 'тест'")
