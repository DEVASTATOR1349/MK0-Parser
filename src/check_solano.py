import sys
sys.path.insert(0, "/app/src")
import gspread, json
from google.oauth2.service_account import Credentials

with open("/app/eva-bot-api-key.json") as f:
    creds_info = json.load(f)
creds = Credentials.from_service_account_info(creds_info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
gc = gspread.authorize(creds)

source = gc.open_by_key("10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8")

# Проверим все листы
for s in source.worksheets():
    try:
        ws = source.worksheet(s.title)
        data = ws.get_all_values()
        for i, row in enumerate(data):
            for cell in row:
                if cell and "solano" in str(cell).lower():
                    print("Лист: %s | Строка %d: %s" % (s.title, i+1, " | ".join(str(c) for c in row[:5])))
                    break
    except:
        pass

# Также проверим старую таблицу
print("\n--- Старая таблица ---")
source2 = gc.open_by_key("1j98FzWldWKJmnn22QNuTsraMMwhVMRijemsEOif8RI0")
for s in source2.worksheets():
    try:
        ws = source2.worksheet(s.title)
        data = ws.get_all_values()
        for i, row in enumerate(data):
            for cell in row:
                if cell and "solano" in str(cell).lower():
                    print("Лист: %s | Строка %d: %s" % (s.title, i+1, " | ".join(str(c) for c in row[:5])))
                    break
    except:
        pass
