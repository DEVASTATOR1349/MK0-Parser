#!/usr/bin/env python3
"""Simple fix: remove ALL Instagram 27th rows, write correct ones."""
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
header = rows[0] if rows else []

# The correct Instagram 27th data (from our clean Apify API call via parser_instagram.py)
# Multi-account projects keep last N distinct values
CORRECT_INSTA_27 = [
    ("ВсеСвои", "32021"),
    ("ИПХ", "0"),
    ("Номос", "206405"),
    ("ДокторВолос", "0"),
    ("Кристина", "145975"),
    ("ДенисСамара", "45869"),   # inmedos.samara
    ("ДенисСамара", "42848"),   # inmedos  (from second batch; first only had 45869)
    ("ЛондонРУ", "92"),
    ("ЛондонАНГЛ", "2215"),
    ("Эвелина", "1304"),
    ("Ангелина", "245"),
    ("Медтайм", "4489"),        # medplus_clinic (NOT 9519496 from reel)
    ("Restik", "4506"),
    ("Импровизация", "978"),
    ("Роксана", "28704"),
    ("ГинекологСюсан", "17561"),
    ("ВилстримРу", "1"),
    ("ВилстримАзер", "0"),
    ("АйфоныАйфоника", "1812"),
    ("ВсеСвоиПитер", "24"),
    ("ВсеСвоиКраснодар", "175"),
    ("AI Factroy", "4"),        # aifactory_ru
    ("AI Factroy", "79"),       # ai_factory_b2b
    ("SALANO", "1304"),
]

# Remove ALL Instagram 27th rows, fix VK format, then write correct ones
fixed_rows = [header]
vk_fixed = 0

for r in rows[1:]:
    row = list(r)
    
    # Fix VK rows with wrong column order
    if len(row) >= 4:
        a_val = str(row[0]).strip()
        b_val = str(row[1]).strip()
        d_val = str(row[3]).strip()
        if not a_val.startswith("202") and d_val.startswith("202") and \
           ("vk.com" in b_val.lower() or "vk.ru" in b_val.lower()):
            row = [d_val, a_val, b_val, str(row[2])]
            vk_fixed += 1
    
    # Skip ALL Instagram 27th rows
    if len(row) >= 4:
        date = str(row[0]).strip()
        plat = str(row[2]).strip().lower()
        if "2026-05-27" in date and plat == "instagram":
            continue
    
    fixed_rows.append(row)

# Append correct Instagram 27th data
for name, val in CORRECT_INSTA_27:
    fixed_rows.append(["2026-05-27", name, "Instagram", val])

print(f"VK rows fixed: {vk_fixed}")
print(f"Total: {len(rows)} → {len(fixed_rows)} rows (removed {len(rows)-len(fixed_rows)})")
print(f"Instagram 27th entries: {len(CORRECT_INSTA_27)}")

# Write back
svc.spreadsheets().values().clear(spreadsheetId=SID, range="ДанныеПарсинга!A:D", body={}).execute()
svc.spreadsheets().values().update(
    spreadsheetId=SID, range="ДанныеПарсинга!A:D",
    valueInputOption="USER_ENTERED",
    body={"values": fixed_rows}
).execute()
print("✅ Done")
