#!/usr/bin/env python3
"""Clean up Instagram rows and write only correct ones."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

res = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute()
rows = res.get("values", [])
header = rows[0] if rows else []

# Remove ALL Instagram rows from 27 May that came from the failed run (the `reel` one)
# The reel entry has value 9519496 (no comma formatting)
insta_27_rows = []
other_rows = []
for r in rows[1:]:
    if len(r) >= 4 and "2026-05-27" in r[0] and r[2].lower() == "instagram":
        insta_27_rows.append(r)
    else:
        other_rows.append(r)

print(f"Instagram 27th rows to remove: {len(insta_27_rows)}")
print(f"Other rows: {len(other_rows)}")
for r in insta_27_rows:
    print(f"  {r[1]:25s} | {r[3]}")

new_data = [header] + other_rows
svc.spreadsheets().values().clear(spreadsheetId=SID, range="ДанныеПарсинга!A:D", body={}).execute()
svc.spreadsheets().values().update(
    spreadsheetId=SID, range="ДанныеПарсинга!A:D",
    valueInputOption="USER_ENTERED",
    body={"values": new_data}
).execute()
print(f"Done. Written {len(other_rows)} rows back (removed {len(insta_27_rows)})")
