#!/usr/bin/env python3
"""Compare ДанныеПарсинга vs тест sheet for 27th May data."""
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from collections import defaultdict

K = "/app/eva-bot-api-key.json"
SID = "10S1xijZ4ZNXVB4JQKyBylFmc7N_jwazHKSTc9pNj-t8"
c = service_account.Credentials.from_service_account_file(K, scopes=["https://www.googleapis.com/auth/spreadsheets"])
svc = build("sheets", "v4", credentials=c)

# Read both sheets
dp = svc.spreadsheets().values().get(spreadsheetId=SID, range="ДанныеПарсинга!A:D").execute().get("values", [])
tt = svc.spreadsheets().values().get(spreadsheetId=SID, range="тест!A:D").execute().get("values", [])

TODAY = "2026-05-27"

# Build тест lookup: (name, platform) -> value (last kept)
test_lookup = {}
for r in tt[1:]:
    if len(r) >= 4:
        name = r[1].strip()
        plat = r[2].strip()
        val = r[3].strip()
        key = (name, plat)
        test_lookup[key] = val  # last value wins (already deduped)

# Build ДанныеПарсинга today entries
dp_entries = defaultdict(list)  # (name, plat) -> [values]
for r in dp[1:]:
    if len(r) >= 4 and TODAY in r[0]:
        name = r[1].strip()
        plat = r[2].strip()
        val = r[3].strip()
        dp_entries[(name, plat)].append(val)

# Dedup dp values (keep last)
dp_lookup = {}
for key, vals in dp_entries.items():
    seen = []
    for v in reversed(vals):
        if v not in seen:
            seen.append(v)
    seen.reverse()
    dp_lookup[key] = seen[-1]  # keep last unique

print("=" * 80)
print("СРАВНЕНИЕ: ДанныеПарсинга vs тест (данные за 27.05)")
print("=" * 80)

# Find differences
all_keys = set(list(dp_lookup.keys()) + list(test_lookup.keys()))

additions = []  # in test but not in dp
deletions = []  # in dp but not in test
changes = []    # different values

TODAY = "2026-05-27"

for key in sorted(all_keys):
    dp_val = dp_lookup.get(key)
    test_val = test_lookup.get(key)
    
    if dp_val is None and test_val is not None:
        additions.append((key, test_val))
    elif test_val is None and dp_val is not None:
        deletions.append((key, dp_val))
    elif dp_val != test_val:
        changes.append((key, dp_val, test_val))

# Stats
print(f"\n📊 Статистика:")
print(f"  ДанныеПарсинга: {len(dp_lookup)} уникальных (проект+площадка)")
print(f"  тест: {len(test_lookup)} уникальных")

# First: summary of key differences counts
print(f"\n📋 Различия:")
print(f"  • Добавлено в тест (нет в ДанныеПарсинга): {len(additions)}")
print(f"  • Удалено из теста (есть в ДанныеПарсинга): {len(deletions)}")
print(f"  • Изменено значений: {len(changes)}")

if additions:
    print(f"\n🟢 Добавлено в тест:")
    for (name, plat), val in sorted(additions):
        print(f"  {name:25s} | {plat:15s} | {val}")

if deletions:
    print(f"\n🔴 Есть в ДанныеПарсинга, нет в тесте:")
    for (name, plat), val in sorted(deletions):
        print(f"  {name:25s} | {plat:15s} | {val}")

if changes:
    print(f"\n🟡 Разные значения (ДанныеПарсинга → тест):")
    for (name, plat), dp_val, test_val in sorted(changes):
        print(f"  {name:25s} | {plat:15s} | {dp_val:>10} → {test_val:>10}")

# Full comparison table
print(f"\n{'=' * 80}")
print(f"{'ПОЛНОЕ СРАВНЕНИЕ (только различающиеся)':^80}")
print(f"{'=' * 80}")
print(f"{'Проект':25s} {'Площадка':20s} {'ДанныеПарсинга':>15s} {'тест':>10s}")
print(f"{'-' * 75}")

diff_count = 0
for key in sorted(all_keys):
    dp_val = dp_lookup.get(key, "—")
    test_val = test_lookup.get(key, "—")
    if dp_val != test_val:
        diff_count += 1
        print(f"{key[0]:25s} {key[1]:20s} {str(dp_val):>15s} {str(test_val):>10s}")

if diff_count == 0:
    print("  ✅ ВСЕ СОВПАДАЕТ — различий нет")

print(f"\n{'=' * 80}")
print(f"Итого различий: {diff_count}")
print(f"{'=' * 80}")
