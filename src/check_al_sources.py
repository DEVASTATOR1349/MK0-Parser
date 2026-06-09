import sys
sys.path.insert(0, "/app/src")
import gspread, json, requests
from google.oauth2.service_account import Credentials

with open("/app/eva-bot-api-key.json") as f:
    creds_info = json.load(f)
creds = Credentials.from_service_account_info(creds_info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
gc = gspread.authorize(creds)

source = gc.open_by_key("1j98FzWldWKJmnn22QNuTsraMMwhVMRijemsEOif8RI0")

# Покажи все листы
for sheet in source.worksheets():
    print("Лист: %s (gid=%s)" % (sheet.title, sheet.id))

# Читаем ВсеИсточники
print("\n=== ВсеИсточники ===")
try:
    ws = source.worksheet("ВсеИсточники")
    data = ws.get_all_values()
    for row in data:
        if len(row) >= 3 and "ангелина" in row[0].strip().lower() and ("youtube" in row[1].strip().lower() or "instagram" in row[1].strip().lower()):
            print("%s | %s | %s" % (row[0], row[1], row[2]))
except Exception as e:
    print("Нет листа ВсеИсточники:", e)
