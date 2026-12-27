"""Download explicitly selected GWAR viewer records via the gwar.py CLI."""

import hashlib
import json
import re
import sys
from urllib.parse import quote

from research_common import (MAX_RESPONSE_BYTES, SourceError, bounded_file_bytes, checked_directory,
                             private_bytes, state_lock, timestamp)

LINK = re.compile(
    r"(?<![\w./@-])(?:https?://)?gwar\.mil\.ru/documents/view/"
    r"(?:(?P<deal>[0-9]+)/?|\?(?:[^\s&#]+&)*?id=(?P<document>[0-9]+))"
    r"(?=$|[?#&\s)\]>,.;\"'])", re.I)
RECORD = re.compile(
    r"""['"]_type['"]\s*:\s*['"](deal|document)['"]\s*,\s*['"]_id['"]\s*:\s*['"]([0-9]+)['"]"""
    r"""[^{}]*?['"]_source['"]\s*:\s*\{(.*?)\}""", re.S)
PAIR = re.compile(r"""['"](\w+)['"]\s*:\s*(['"])((?:\\.|(?!\2)[^\\])*)\2""", re.S)


def records(args):
    inputs = list(args.docs)
    if args.file:
        raw = bounded_file_bytes(args.file, MAX_RESPONSE_BYTES)
        if raw is None:
            raise SourceError("GWAR: файл со ссылками не найден.")
        inputs.append(raw.decode("utf-8-sig"))
    selected = {}
    for text in inputs:
        matches = list(LINK.finditer(text))
        if not matches:
            raise SourceError("Укажите ссылку GWAR /documents/view/123/ или /documents/view/?id=123.")
        for match in matches:
            selected[match.lastgroup, match.group(match.lastgroup)] = None
    if not selected:
        raise SourceError("Нет ссылок GWAR.")
    return selected


def page_list(client, kind, number, unpack_hits, max_pages):
    fields = {"document_id": number}
    owner = "parent_id"
    if kind == "deal":
        owner = "deal_box_id"
        fields[owner] = number
    pages, ids, paths = [], set(), set()
    total = None
    metadata_size = 0
    while total is None or len(pages) < total:
        query = {"indices": "gwar_document", "entities": "document_image",
                 "queryFields": fields, "filterFields": None, "facetField": None,
                 "from": len(pages), "size": 500, "builderType": "DocumentView"}
        hits, count = unpack_hits(client.request("/gt_data/?builder=DocumentView", query))
        if not count:
            raise SourceError("GWAR: сканов нет.")
        if count > max_pages:
            raise SourceError(f"GWAR: {count} страниц, лимит --max-pages {max_pages}.")
        if (total is not None and count != total) or not hits or len(pages) + len(hits) > count:
            raise SourceError("GWAR: неполный или изменившийся список страниц.")
        total = count
        # Bound the accumulated manifest as well as each HTTP response.
        metadata_size += len(json.dumps(hits, ensure_ascii=False).encode())
        if metadata_size > MAX_RESPONSE_BYTES:
            raise SourceError("GWAR: слишком большой список страниц.")
        for hit in hits:
            if hit.get("_type", "document_image") != "document_image":
                raise SourceError("GWAR: неверный тип записи страницы.")
            page = hit["_source"]
            if str(page.get(owner)) != number:
                raise SourceError("GWAR: страница другого документа.")
            raw = page.get("path")
            path = raw.replace("\\", "/").lstrip("/") if isinstance(raw, str) else ""
            if not path or any(p in ("", ".", "..") for p in path.split("/")):
                raise SourceError("GWAR: неверный путь к скану.")
            if str(hit["_id"]) in ids or path in paths:
                raise SourceError("GWAR: повтор страницы в выдаче.")
            ids.add(str(hit["_id"]))
            paths.add(path)
            pages.append({"id": hit["_id"], "source": page, "path": quote(path)})
    position = "position_in_deal" if kind == "deal" else "position_in_doc"
    if all(str(p["source"].get(position)).isdecimal() for p in pages):
        pages.sort(key=lambda p: int(p["source"][position]))
    return pages


def save_scans(client, directory, info, variant):
    # Keep a separate immutable list for each rendition. Never mix changed page orders.
    with checked_directory(directory, create=True) as (folder, fd):
        def leaf(name):
            return name if fd is not None else folder / name

        index = leaf("info.json")
        old = bounded_file_bytes(index, MAX_RESPONSE_BYTES, dir_fd=fd)
        if old is None:
            if any(folder.iterdir()):
                raise SourceError("GWAR: папка не пуста и не содержит info.json.")
            data = json.dumps(dict(info, retrieved=timestamp()), ensure_ascii=False, indent=2).encode()
            if len(data) > MAX_RESPONSE_BYTES:
                raise SourceError("GWAR: слишком большой список страниц.")
            private_bytes(index, data, dir_fd=fd, overwrite=True)
        else:
            previous = json.loads(old)
            if not isinstance(previous, dict) or any(previous.get(k) != v for k, v in info.items()):
                raise SourceError("GWAR: описание или список страниц изменились; выберите другую папку.")

        for n, page in enumerate(info["pages"], 1):
            name = leaf(f"{n:04d}.jpg")
            digest = leaf(f"{n:04d}.sha256")
            expected = bounded_file_bytes(digest, 64, dir_fd=fd)
            saved = bounded_file_bytes(name, MAX_RESPONSE_BYTES, dir_fd=fd)
            if saved is not None and hashlib.sha256(saved).hexdigest().encode() == expected:
                continue
            body = client.request(f"/cdn/{variant}/{page['path']}", jpeg=True)
            private_bytes(name, body, dir_fd=fd, overwrite=True)
            private_bytes(digest, hashlib.sha256(body).hexdigest().encode(), dir_fd=fd, overwrite=True)
            print(f"{folder.name}: {n}/{len(info['pages'])}", flush=True)


def download(args, out, client, unpack_hits):
    selected = records(args)
    variant = "imageloadfull" if args.original else "imagesfww"
    failed = False
    with state_lock(out / ".gwar-download.lock"):
        for kind, number in selected:
            route = "/documents/view/" + (f"{number}/" if kind == "deal" else f"?id={number}")
            try:
                client.referer = client.base + route
                match = RECORD.search(client.request(route, as_json=False))
                if not match or match.groups()[:2] != (kind, number):
                    raise SourceError("GWAR: не подтверждены тип и номер записи.")
                metadata = {key: re.sub(r"\\(.)", r"\1", value)
                            for key, _, value in PAIR.findall(match.group(3))}
                info = {"url": client.base + route, "type": kind, "id": number,
                        "document": metadata, "variant": variant,
                        "pages": page_list(client, kind, number, unpack_hits, args.max_pages)}
                folder = out / f"{kind}-{number}-{variant}"
                print(f"{route}: {len(info['pages'])} -> {folder.name}", flush=True)
                save_scans(client, folder, info, variant)
            except SourceError as exc:
                if exc.status in (401, 403, 429, 500, 502, 503, 504):
                    raise
                print(f"{route}: {exc}", file=sys.stderr)
                failed = True
    return int(failed)
