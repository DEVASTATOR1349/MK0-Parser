#!/usr/bin/env python3
"""
Поиск конкурентов для НОМОС КЛИНИК + запись в Google Sheets.
Запускается внутри контейнера apify-parser (все токены уже есть).

Использует:
- YouTube Data API v3 (ключ в .env)
- Apify (Instagram Profile Scraper) — по желанию
- Google Sheets API (сервисный аккаунт)

Заполняет таб «Отчёт по конкурентам» (GID: 1334134147)
в таблице https://docs.google.com/spreadsheets/d/1zVNwBX7e8FIZ-0bP7qU2UTbueXrukoev0NbSCS9EwHQ/
"""

import json
import os
import re
import sys
import time
from datetime import datetime
from typing import Any

import requests
from google.oauth2 import service_account
from googleapiclient.discovery import build

# ── Подключаем существующий sheets.py для доступа к таблицам ──
sys.path.insert(0, "/app/src")
from sheets import _get_service as get_sheets_service

# ── Конфигурация ──
COMPETITORS_SHEET_ID = "1zVNwBX7e8FIZ-0bP7qU2UTbueXrukoev0NbSCS9EwHQ"
REPORT_TAB = "Отчёт по конкурентам"  # GID: 1334134147
REPORT_GID = 1334134147

YT_KEY = os.getenv("YOUTUBE_API_KEY", "")
APIFY_TOKEN = os.getenv("APIFY_API_TOKEN", "")
APIFY_TOKEN_BACKUP = os.getenv("APIFY_API_TOKEN_BACKUP", "")

# Сколько запросов в сутки к Apify (лимит от тебя — 10–20)
APIFY_DAILY_LIMIT = 20

# Поисковые запросы для YouTube (ключевые — «косметология Москва»)
YT_SEARCH_QUERIES = [
    "косметология Москва клиника",
    "лазерная косметология Москва",
    "пластическая хирургия Москва",
    "инъекционная косметология Москва",
    "трихология Москва",
    "дерматолог косметолог Москва",
    "аппаратная косметология Москва",
    "нити лицо Москва клиника",
    "омоложение лица Москва",
    "бьюти клиника Москва",
    "лечение акне Москва",
    "пересадка волос Москва",
    "эстетическая медицина Москва",
]

# Ключевые слова-мусор (пропускаем такие каналы)
SKIP_KEYWORDS = [
    "песня", "музыка", "игра", "фильм", "кино", "сериал",
    "юмор", "прикол", "рецепт", "кулинария", "путешествия",
    "мск 24", "новости", "спорт", "футбол",
    "собчак", "бородина", "ургант",
]


def get_sheets():
    """Получаем Sheets API сервис через существующий _get_service."""
    return get_sheets_service()


def get_existing_competitors(service) -> set:
    """
    Читаем уже существующие строки из «Отчёт по конкурентам».
    Возвращаем множество ссылок, чтобы не дублировать.
    """
    try:
        result = service.spreadsheets().values().get(
            spreadsheetId=COMPETITORS_SHEET_ID,
            range=f"{REPORT_TAB}!C:C"  # Колонка C = ссылки
        ).execute()
        values = result.get("values", [])
        # Пропускаем заголовок (первая строка)
        existing = set()
        for row in values[1:]:
            if row and row[0].strip():
                # Разбиваем ссылки через запятую/пробел
                for link in re.split(r'[,;\s]+', row[0].strip()):
                    link = link.strip().rstrip('/')
                    if link:
                        existing.add(link.lower())
        print(f"  Существующих ссылок в таблице: {len(existing)}")
        return existing
    except Exception as e:
        print(f"  ⚠️ Ошибка чтения таблицы: {e}")
        return set()


def search_youtube_channels(service, existing_links: set) -> list[dict]:
    """
    Ищем каналы на YouTube по ключевым запросам через API.
    """
    if not YT_KEY:
        print("  ❌ YOUTUBE_API_KEY не задан")
        return []

    found = []
    seen_handles = set()

    for query in YT_SEARCH_QUERIES:
        print(f"  🔍 YouTube: «{query}»")
        try:
            url = (
                f"https://youtube.googleapis.com/youtube/v3/search"
                f"?part=snippet"
                f"&q={requests.utils.quote(query)}"
                f"&type=channel"
                f"&maxResults=10"
                f"&key={YT_KEY}"
            )
            resp = requests.get(url, timeout=15)
            if resp.status_code != 200:
                print(f"    ⚠️ Код {resp.status_code}: {resp.text[:100]}")
                continue

            data = resp.json()
            items = data.get("items", [])
            for item in items:
                channel_id = item["id"]["channelId"]
                snippet = item["snippet"]
                title = snippet.get("title", "").strip()
                description = snippet.get("description", "").strip()
                # Пытаемся найти handle (то, что после @)
                custom_url = snippet.get("customUrl", "")
                handle = custom_url.lstrip("@") if custom_url else channel_id

                # Пропускаем мусор
                if any(kw.lower() in title.lower() for kw in SKIP_KEYWORDS):
                    continue

                links = [
                    f"https://www.youtube.com/channel/{channel_id}",
                    f"https://www.youtube.com/@{handle}" if custom_url else "",
                ]
                links = [l for l in links if l]

                # Проверяем дубликаты
                is_duplicate = False
                for link in links:
                    clean = link.lower().rstrip('/')
                    if clean in existing_links or handle in seen_handles:
                        is_duplicate = True
                        break
                if is_duplicate:
                    continue

                seen_handles.add(handle)

                found.append({
                    "name": title,
                    "category": "Прямой — клиника / косметолог",
                    "links": ", ".join(links),
                    "subscribers": "—",
                    "positioning": description[:200] if description else "YouTube-канал по косметологии",
                    "services": "Косметологические услуги (по описанию канала)",
                    "price_segment": "—",
                    "strengths": f"Канал на YouTube. {description[:100]}",
                    "weaknesses": "—",
                    "tov": "—",
                    "audience": "—",
                    "activity": "—",
                    "formats": "YouTube",
                    "threat_level": "—",
                    "borrow": "—",
                    "conclusion": f"Новый. Найден по запросу «{query}».",
                    "source": "youtube",
                })

            # Пауза между запросами
            time.sleep(0.5)

        except Exception as e:
            print(f"    ❌ Ошибка: {e}")
            continue

    # Удаляем дубликаты по имени (если один канал нашелся по разным запросам)
    unique = {}
    for item in found:
        key = item["name"].lower()
        if key not in unique:
            unique[key] = item
        else:
            # Объединяем запросы-источники
            unique[key]["conclusion"] += f"\nТакже найден по «{item['source']}»"

    print(f"  ✅ Найдено YouTube каналов: {len(unique)}")
    return list(unique.values())


def search_instagram_via_apify(existing_links: set) -> list[dict]:
    """
    Ищем Instagram профили через Apify Instagram Profile Scraper.
    Используем поиск по ключевым словам.
    Лимит: не больше APIFY_DAILY_LIMIT запросов в день.
    
    ВНИМАНИЕ: Instagram Search требует актора apify/instagram-search-scraper
    или мы используем прямой поиск через Instagram (если есть куки).
    
    Пока упрощённо — ищем через YouTube-контент (упоминания Instagram).
    """
    print("  🔍 Instagram: ищем через поиск (упрощённо)")
    
    # Ищем упоминания Instagram в результатах YouTube
    # (интеграция с Apify — следующий этап)
    
    return []


def write_to_sheet(service, rows: list[list[Any]]):
    """
    Дописываем новые строки в «Отчёт по конкурентам».
    """
    if not rows:
        print("  Нет новых строк для записи")
        return 0

    headers = [
        "Конкурент (название)", "Категория", "Ссылки (сайт/соцсети)",
        "Подписчики (всего)", "Позиционирование / УТП", "Услуги / специализация",
        "Ценовой сегмент", "Сильные стороны", "Слабые стороны / точки роста",
        "ToV и стиль контента", "ЦА (основной сегмент)", "Активность / частота",
        "Контент-форматы", "Уровень угрозы (1-10)", "Что можно позаимствовать",
        "Общая оценка / выводы"
    ]

    # Маппинг наших полей в колонки
    field_to_col = {
        "name": 0, "category": 1, "links": 2, "subscribers": 3,
        "positioning": 4, "services": 5, "price_segment": 6,
        "strengths": 7, "weaknesses": 8, "tov": 9, "audience": 10,
        "activity": 11, "formats": 12, "threat_level": 13,
        "borrow": 14, "conclusion": 15,
    }

    values = []
    for row in rows:
        vals = [""] * 16
        for key, col in field_to_col.items():
            if key in row:
                vals[col] = str(row[key])
        values.append(vals)

    total = 0
    batch_size = 10
    for i in range(0, len(values), batch_size):
        batch = values[i:i + batch_size]
        try:
            result = service.spreadsheets().values().append(
                spreadsheetId=COMPETITORS_SHEET_ID,
                range=f"{REPORT_TAB}!A:P",
                valueInputOption="USER_ENTERED",
                insertDataOption="INSERT_ROWS",
                body={"values": batch}
            ).execute()
            added = len(batch)
            total += added
            print(f"  ✅ Записано строк: {added}")
        except Exception as e:
            print(f"  ❌ Ошибка записи: {e}")
            break

    return total


def main():
    print("=" * 60)
    print("🔍 ПОИСК КОНКУРЕНТОВ ДЛЯ НОМОС КЛИНИК")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 1. Подключаемся к Sheets
    service = get_sheets()
    if not service:
        print("❌ Не удалось подключиться к Google Sheets")
        return

    # 2. Читаем существующих конкурентов (чтобы не дублировать)
    print("\n📋 Шаг 1: Читаем существующие записи...")
    existing = get_existing_competitors(service)
    print(f"   Найдено {len(existing)} существующих ссылок")

    # 3. Ищем новых через YouTube API
    print("\n📺 Шаг 2: Поиск через YouTube API...")
    youtube_results = search_youtube_channels(service, existing)
    print(f"   YouTube: {len(youtube_results)} новых каналов")

    # 4. Ищем через Instagram (пока упрощённо)
    print("\n📸 Шаг 3: Поиск Instagram...")
    instagram_results = search_instagram_via_apify(existing)
    print(f"   Instagram: {len(instagram_results)} новых профилей")

    # 5. Объединяем результаты
    all_new = youtube_results + instagram_results
    print(f"\n📊 Шаг 4: Итого новых конкурентов: {len(all_new)}")

    # 6. Пишем в таблицу
    if all_new:
        print(f"\n📝 Шаг 5: Запись в Google Sheets...")
        written = write_to_sheet(service, all_new)
        print(f"\n🎉 Записано строк: {written}")
    else:
        print("\n✅ Новых конкурентов не найдено")

    # 7. Выводим топ для информации
    if all_new:
        print(f"\n📋 Первые {min(10, len(all_new))} найденных:")
        for item in all_new[:10]:
            print(f"   • {item['name']} — {item['links'][:60]}...")

    print("\n" + "=" * 60)
    print(f"ГОТОВО. Всего новых: {len(all_new)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
