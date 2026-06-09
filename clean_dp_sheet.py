#!/usr/bin/env python3
"""Clean ДанныеПарсинга: remove duplicates, keep latest value per project+platform.
Same dedup logic as тест sheet but applied to ALL dates, not just today."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from collections import defaultdict

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

res = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute()
rows = res.get("values", [])
header = rows[0] if rows else []

# Multi-account projects that keep 2 values per date+platform
MULTI_VAL = {
    ("ДенисСамара", "Instagram"),
    ("AI Factroy", "Instagram"),
}

# Group all rows by (date, name, platform)
from collections import OrderedDict
groups = defaultdict(list)

for r in rows[1:]:
    if len(r) >= 4:
        date = r[0].strip()
        name = r[1].strip()
        platform = r[2].strip()
        value = r[3].strip()
        groups[(date, name, platform)].append(value)

# Dedup: keep last N distinct values per group
output = [header]
total_raw = 0
total_dedup = 0

for key in sorted(groups.keys()):
    date, name, platform = key
    values = groups[key]
    
    # Unique preserving order, last wins
    seen = []
    for v in reversed(values):
        if v not in seen:
            seen.append(v)
    seen.reverse()
    
    max_keep = 2 if (name, platform) in MULTI_VAL else 1
    kept = seen[-max_keep:] if len(seen) > max_keep else seen
    
    total_raw += len(values)
    total_dedup += len(kept)
    
    for v in kept:
        output.append([date, name, platform, v])

print(f"Total rows before: {len(rows)}")
print(f"Groups (date+name+platform): {len(groups)}")
print(f"Raw entries: {total_raw}")
print(f"After dedup: {total_dedup}")
print(f"Total rows after: {len(output)}")

# Write back to sheet
svc.spreadsheets().values().clear(spreadsheetId=SID, range="ДанныеПарсинга!A:D", body={}).execute()
svc.spreadsheets().values().update(
    spreadsheetId=SID, range="ДанныеПарсинга!A:D",
    valueInputOption="USER_ENTERED",
    body={"values": output}
).execute()
print(f"✅ Done. Written {len(output)} rows to ДанныеПарсинга")
