#!/usr/bin/env python3
"""Analyze sheet data: 26th Instagram entries for ДенисСамара and AI Factroy, today's Instagram duplicates, and VK rows 1927-1936."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

res = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute()
rows = res.get("values", [])

print(f"Total rows: {len(rows)}")

# 1. ДенисСамара and AI Factroy on 26th
print("\n=== ДенисСамара + AI Factroy on 2026-05-26 ===")
for i, r in enumerate(rows[1:], start=2):
    if len(r) >= 4:
        name = r[1].strip()
        date = r[0].strip()
        plat = r[2].strip().lower()
        if "2026-05-26" in date and plat == "instagram":
            if "денис" in name.lower() or "ai" in name.lower() or "фактор" in name.lower():
                print(f"  Row {i}: {r}")

# 2. Today's Instagram duplicates
print("\n=== Today's Instagram (2026-05-27) ===")
for i, r in enumerate(rows[1:], start=2):
    if len(r) >= 4:
        date = r[0].strip()
        plat = r[2].strip().lower()
        if "2026-05-27" in date and plat == "instagram":
            print(f"  Row {i}: {r}")

# 3. VK rows 1927-1936
print("\n=== VK ROWS ~1927-1936 ===")
for i, r in enumerate(rows):
    if 1926 <= i <= 1936:
        print(f"  Row {i}: {r}")
