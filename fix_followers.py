"""Фикс: убираем текстовый формат из колонки Подписчиков в ДанныеПарсинга."""
import json, sys, os

import google.oauth2.service_account
import googleapiclient.discovery

SPREADSHEET_ID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
TAB = "ДанныеПарсинга"
KEY_PATH = "/app/eva-bot-api-key.json"

creds = google.oauth2.service_account.Credentials.from_service_account_file(
    KEY_PATH,
    scopes=["https://www.googleapis.com/auth/spreadsheets"],
)
service = googleapiclient.discovery.build("sheets", "v4", credentials=creds)

# Читаем все данные
result = service.spreadsheets().values().get(
    spreadsheetId=SPREADSHEET_ID,
    range=f"{TAB}!A:D",
).execute()
values = result.get("values", [])

if not values:
    print("No data")
    sys.exit(0)

print(f"Total rows: {len(values)} (including header)")

fixes = []
for i, row in enumerate(values):
    if len(row) < 4:
        continue
    val = row[3].strip() if row[3] else ""
    if not val:
        continue
    # Remove leading apostrophe (text format marker)
    if val.startswith("'"):
        val = val[1:]
    # Try to convert to number
    try:
        num = int(val) if val.isdigit() else int(float(val.replace(",", ".")))
        if i > 0:  # skip header
            fixes.append((i, num))
            print(f"  Row {i+1}: '{row[3]}' -> {num}")
    except (ValueError, TypeError):
        print(f"  Row {i+1}: skip '{val}' (not a number)")

print(f"\nFixes: {len(fixes)}")

if fixes:
    batch_size = 50
    for start in range(0, len(fixes), batch_size):
        batch = fixes[start:start+batch_size]
        data = []
        for row_idx, num in batch:
            data.append({
                "range": f"{TAB}!D{row_idx+1}",
                "values": [[num]],
            })
        body = {"data": data, "valueInputOption": "USER_ENTERED"}
        resp = service.spreadsheets().values().batchUpdate(
            spreadsheetId=SPREADSHEET_ID,
            body=body,
        ).execute()
        print(f"  Batch {start//batch_size + 1}: {len(data)} cells updated, response: {resp.get('totalUpdatedCells')}")

print("Done!")
