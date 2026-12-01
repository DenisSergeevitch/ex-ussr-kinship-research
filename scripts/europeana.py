#!/usr/bin/env python3
"""Search Europeana's public catalogue and retrieve individual metadata records."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder

from research_common import (  # noqa: E402
    SourceClient, SourceError, configure_utf8_stdio, outside_skill, output_json, timestamp,
)

API = "https://api.europeana.eu"
RECORD_PATH = "/record/v2"
CATALOGUE = "https://www.europeana.eu/item"


def record_path(record_id: str) -> str:
    parts = record_id.removeprefix("/").split("/")
    if len(parts) != 2 or any(not part.strip() or part in {".", ".."} for part in parts):
        raise SourceError("Укажите идентификатор Europeana в формате /dataset/record.")
    return "/" + "/".join(quote(part, safe="") for part in parts)


def fetch(client: SourceClient, path: str) -> dict:
    payload = client.request(path)
    if not isinstance(payload, dict) or payload.get("success") is not True:
        raise SourceError("Europeana не подтвердила успешное выполнение запроса.")
    return payload


def search_item(item: dict) -> dict:
    if not isinstance(item, dict) or not isinstance(item.get("id"), str):
        raise SourceError("Europeana вернула карточку без идентификатора.")
    record_id = item["id"]
    # API-generated URLs may include wskey. Use a canonical catalogue locator.
    snapshot = {
        name: value for name, value in item.items()
        if name not in {"guid", "link", "score", "index"}
    }
    title = " / ".join(item.get("title") or [])
    institutions = ", ".join(item.get("dataProvider") or [])
    return {
        "id": record_id,
        "source_title": f"Europeana — {title or record_id}",
        "source_url_or_path": CATALOGUE + record_path(record_id),
        "repository_or_archive": institutions or "Europeana; учреждение оригинала уточнить",
        "archival_reference": f"Europeana ID {record_id}",
        "summary": "Каталожная наводка. Происхождение и содержание сверить по карточке учреждения.",
        "snapshot": snapshot,
    }


def search(
    client: SourceClient, query: str, filters: list[str], start: int, rows: int, *, fulltext: bool = False,
) -> dict:
    profile = "standard,hits" if fulltext else "standard"
    base = "/fulltext" if fulltext else RECORD_PATH
    params = {"query": query, "qf": filters, "start": start, "rows": rows, "profile": profile}
    path = base + "/search.json?" + urlencode(params, doseq=True)
    payload = fetch(client, path)
    total = payload.get("totalResults")
    count = payload.get("itemsCount")
    hits = payload.get("items", [])
    if (type(total) is not int or total < 0 or type(count) is not int
            or not isinstance(hits, list) or count != len(hits)
            or count != min(rows, max(0, total - start + 1))):
        raise SourceError("Europeana вернула несогласованные данные об охвате поиска.")
    items = [search_item(item) for item in hits]
    if len({item["id"] for item in items}) != count:
        raise SourceError("Europeana вернула повторные идентификаторы на одной странице.")
    result = {
        "source": "manual",
        "source_or_domain": "europeana.eu",
        "captured_at": timestamp(),
        "query": params,
        "coverage": {
            "complete": start == 1 and count == total,
            "scope": "europeana-fulltext-results" if fulltext else "europeana-search-results",
            "start": start,
            "returned": count,
            "total_results": total,
        },
        "items": items,
    }
    if fulltext:
        result["highlights"] = payload.get("hits", [])
    return result


def record(client: SourceClient, record_id: str) -> dict:
    path = record_path(record_id)
    payload = fetch(client, RECORD_PATH + path + ".json")
    metadata = payload.get("object")
    if not isinstance(metadata, dict) or metadata.get("about") != "/" + record_id.removeprefix("/"):
        raise SourceError("Europeana вернула карточку с неожиданным идентификатором.")
    return {
        "source": "europeana-record",
        "captured_at": timestamp(),
        "source_url_or_path": CATALOGUE + path,
        "metadata": metadata,
    }


def main() -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    search_parser = commands.add_parser("search", help="Получить одну страницу выдачи")
    search_parser.add_argument("query", help="Запрос в синтаксисе Europeana")
    search_parser.add_argument("--qf", action="append", default=[], help="Повторяемый фильтр Europeana")
    search_parser.add_argument("--start", type=int, default=1)
    search_parser.add_argument("--rows", type=int, default=20)
    search_parser.add_argument("--fulltext", action="store_true", help="Поиск по OCR и доступные контексты совпадений")
    search_parser.add_argument("--out", help="Локальный JSON для register_search.py")
    record_parser = commands.add_parser("record", help="Получить метаданные по Europeana ID")
    record_parser.add_argument("id")
    record_parser.add_argument("--out", help="Локальный JSON карточки")
    args = parser.parse_args()

    if args.command == "search" and (
        not args.query.strip() or not 1 <= args.rows <= 100 or args.start < 1
    ):
        parser.error("Укажите непустой запрос, --rows от 1 до 100 и --start от 1.")
    key = os.environ.get("EUROPEANA_API_KEY", "").strip()
    if not key:
        parser.error("Укажите EUROPEANA_API_KEY в окружении или передайте .env через uv run --env-file.")
    try:
        out = outside_skill(args.out) if args.out else None
        client = SourceClient(API)
        client.opener.addheaders.append(("X-Api-Key", key))
        if args.command == "search":
            result = search(client, args.query, args.qf, args.start, args.rows, fulltext=args.fulltext)
        else:
            result = record(client, args.id)
        output_json(result, out)
    except SourceError as exc:
        print(f"Ошибка Europeana: {exc}", file=sys.stderr)
        return 1
    except (OSError, TypeError, ValueError):
        print("Ошибка Europeana: не удалось обработать ответ или записать файл.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
