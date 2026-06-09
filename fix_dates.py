"""Fix dates in ДанныеПарсинга: 2026-05-24 → 2026-05-25"""
import json, os

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/app/eva-bot-api-key.json"

from google.auth import default
from googleapiclient.discovery import build

SHEET_ID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
TAB = "ДанныеПарсинга"

creds, _ = default()
sheets = build("sheets", "v4", credentials=creds)

# Read all data
result = sheets.spreadsheets().values().get(
    spreadsheetId=SHEET_ID, range=f"'{TAB}'"
).execute()
rows = result.get("values", [])
print(f"Всего строк: {len(rows)}")

# Find rows with wrong date and fix
updates = []
for i, row in enumerate(rows):
    if row and row[0] == "2026-05-24":
        row[0] = "2026-05-25"
        updates.append(i + 1)  # 1-indexed

print(f"Строк с датой 2026-05-24: {len(updates)}")

if updates:
    # Write back all rows in one batch
    result = sheets.spreadsheets().values().update(
        spreadsheetId=SHEET_ID,
        range=f"'{TAB}'!A1",
        body={"values": rows},
        valueInputOption="USER_ENTERED",
    ).execute()
    print(f"Обновлено! Ячеек: {result.get('updatedCells')}")
else:
    print("Нечего исправлять")
