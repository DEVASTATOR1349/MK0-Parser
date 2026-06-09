#!/usr/bin/env python3
"""Sort ДанныеПарсинга by date chronologically."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from datetime import datetime

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

res = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute().get("values", [])
header = res[0] if res else []
rows = res[1:]

def parse_date(d):
    """Parse various date formats into a sortable tuple."""
    d = d.strip()
    
    # Format: DD.MM.YYYY (e.g., 27.05.2026)
    for fmt in ["%d.%m.%Y", "%d.%m.%y"]:
        try:
            dt = datetime.strptime(d, fmt)
            return (dt.year, dt.month, dt.day, 0, 0)
        except:
            pass
    
    # Format: YYYY-MM-DD HH:MM (e.g., 2026-05-26 11:05)
    for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]:
        try:
            dt = datetime.strptime(d[:19], fmt)
            return (dt.year, dt.month, dt.day, dt.hour, dt.minute)
        except:
            pass
    
    # Fallback: try YYYY-MM-DD
    try:
        dt = datetime.strptime(d[:10], "%Y-%m-%d")
        return (dt.year, dt.month, dt.day, 0, 0)
    except:
        pass
    
    # Unknown format, push to end
    print(f"  ⚠️ Unknown date format: {d}")
    return (9999, 0, 0, 0, 0)

# Normalize dates to DD.MM.YYYY format
normalized = []
for r in rows:
    date_str = r[0].strip()
    # Parse and reformat to DD.MM.YYYY
    parsed = None
    for fmt in ["%d.%m.%Y", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]:
        try:
            dt = datetime.strptime(date_str[:19], fmt)
            parsed = dt
            break
        except:
            pass
    
    if parsed:
        new_date = parsed.strftime("%d.%m.%Y")
        r[0] = new_date
    
    normalized.append(r)

# Sort by date, then by project name, then by platform
sorted_rows = sorted(normalized, key=lambda r: (
    parse_date(r[0]) if len(r) >= 1 else (9999, 0, 0, 0, 0),
    r[1].strip().lower() if len(r) >= 2 else "",
    r[2].strip().lower() if len(r) >= 3 else "",
))

# Show date breakdown
from collections import Counter
dates = Counter()
for r in sorted_rows:
    dates[r[0].strip()] += 1

print("Data sorted by date:")
for d, c in sorted(dates.items()):
    print(f"  {d}: {c} rows")

# Write back
output = [header] + sorted_rows
svc.spreadsheets().values().clear(spreadsheetId=SID, range="ДанныеПарсинга!A:D", body={}).execute()
svc.spreadsheets().values().update(
    spreadsheetId=SID, range="ДанныеПарсинга!A:D",
    valueInputOption="USER_ENTERED",
    body={"values": output}
).execute()
print(f"\n✅ Written {len(output)} rows sorted chronologically")
