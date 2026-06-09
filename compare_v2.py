#!/usr/bin/env python3
"""Compare DP vs тест for today, handling date format 27.05.2026."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from collections import defaultdict

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

dp = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute().get("values", [])
tt = svc.spreadsheets().values().get(spreadsheetId=SID, range="тест!A:D").execute().get("values", [])

TODAY_DP = "27.05.2026"

# Test lookup
test_lookup = {}
for r in tt[1:]:
    if len(r) >= 4:
        test_lookup[(r[1].strip(), r[2].strip())] = r[3].strip()

# DP lookup for today
dp_groups = defaultdict(list)
for r in dp[1:]:
    if len(r) >= 4 and TODAY_DP in r[0]:
        dp_groups[(r[1].strip(), r[2].strip())].append(r[3].strip())

dp_lookup = {}
for key, vals in dp_groups.items():
    seen = []
    for v in reversed(vals):
        if v not in seen:
            seen.append(v)
    seen.reverse()
    dp_lookup[key] = seen[-1]

# Compare
all_keys = set(list(dp_lookup.keys()) + list(test_lookup.keys()))
same = 0
added = []
removed = []
changed = []

for key in sorted(all_keys):
    dp_val = dp_lookup.get(key)
    tt_val = test_lookup.get(key)
    if dp_val == tt_val:
        same += 1
    elif dp_val is None:
        added.append((key, tt_val))
    elif tt_val is None:
        removed.append((key, dp_val))
    else:
        changed.append((key, dp_val, tt_val))

print(f"DP today entries: {len(dp_lookup)}")
print(f"Тест entries: {len(test_lookup)}")
print(f"Совпадает: {same}")
print(f"В тест есть, в DP нет: {len(added)}")
print(f"В DP есть, в тест нет: {len(removed)}")
print(f"Разные значения: {len(changed)}")

if added:
    print("\n🟢 В тест есть, в DP нет:")
    for (n, p), v in added:
        print(f"  {n:25s} | {p:15s} | {v}")

if removed:
    print("\n🔴 В DP есть, в тест нет:")
    for (n, p), v in removed:
        print(f"  {n:25s} | {p:15s} | {v}")

if changed:
    print("\n🟡 Разные значения:")
    for (n, p), a, b in changed:
        print(f"  {n:25s} | {p:15s} | DP={a} | тест={b}")

if same == len(test_lookup) == len(dp_lookup):
    print("\n✅ ПОЛНОЕ СОВПАДЕНИЕ!")
