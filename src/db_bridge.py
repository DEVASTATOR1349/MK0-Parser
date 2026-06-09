"""
HTTP-мост из контейнеров Марк0/Марк1 в единую SQL БД.
Вызывается после write_results() — стучится на localhost:18900/api/*/import
"""

import requests, json, os

API_BASE = os.getenv("CONC_API_URL", "http://host.docker.internal:18900/api")


def bridge_competitors(rows, client_name, client_title=None, sheet_id=None, source=None, enriched=False):
    """Вызвать после write_results() в search_competitors.py (Марк1)"""
    if not rows:
        return 0
    try:
        payload = {
            "client": client_name,
            "client_title": client_title,
            "sheet_id": sheet_id,
            "rows": rows,
            "source": source,
            "enriched": enriched,
        }
        r = requests.post(f"{API_BASE}/competitors/import", json=payload, timeout=30)
        data = r.json()
        if data.get("status") == "ok":
            print(f"  [SQL] Записано {data[written]} конкурентов в БД")
            return data["written"]
        else:
            print(f"  [SQL] Ошибка: {data.get(message)}")
            return 0
    except Exception as e:
        print(f"  [SQL] HTTP error: {e}")
        return 0


def bridge_followers(rows, client_name, client_title=None, sheet_id=None, config=None):
    """Вызвать после write_results() в main.py Марк0"""
    if not rows:
        return 0
    try:
        payload = {
            "client": client_name,
            "client_title": client_title,
            "sheet_id": sheet_id,
            "rows": rows,
        }
        r = requests.post(f"{API_BASE}/followers/import", json=payload, timeout=30)
        data = r.json()
        if data.get("status") == "ok":
            print(f"  [SQL] Записано {data[written]} строк фолловеров в БД")
            return data["written"]
        else:
            print(f"  [SQL] Ошибка: {data.get(message)}")
            return 0
    except Exception as e:
        print(f"  [SQL] HTTP error: {e}")
        return 0
