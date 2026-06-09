import sys
sys.path.insert(0, "/app/src")
import gspread, json
from google.oauth2.service_account import Credentials

with open("/app/eva-bot-api-key.json") as f:
    creds_info = json.load(f)
creds = Credentials.from_service_account_info(creds_info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
gc = gspread.authorize(creds)

source = gc.open_by_key("10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8")
ws = source.worksheet("ВсеИсточники")
data = ws.get_all_values()

tasks = []
for row in data:
    if len(row) >= 3:
        if "solano" in row[0].strip().lower():
            tasks.append((row[0].strip(), row[1].strip(), row[2].strip()))

print("Найдено записей: %d" % len(tasks))
for t in tasks:
    print("|||".join(t))
