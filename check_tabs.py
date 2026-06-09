#!/usr/bin/env python3
"""Check sheet tabs and write clean data to 'тест'."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

# Check tabs
sheets_list = svc.spreadsheets().get(spreadsheetId=SID).execute()
for s in sheets_list.get("sheets", []):
    p = s.get("properties", {})
    print(f"Tab: {p.get('title')} (gid={p.get('sheetId')})")

# Check тест tab
try:
    r = svc.spreadsheets().values().get(spreadsheetId=SID, range="тест!A:D").execute()
    rows = r.get("values", [])
    print(f"\nтест sheet: {len(rows)} rows")
    for row in rows[:10]:
        print(f"  {row}")
except Exception as e:
    print(f"\nтест sheet error: {e}")
