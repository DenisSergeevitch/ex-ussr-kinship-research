"""Local checkpoints and bounded, read-only HTTP for source search helpers."""

from __future__ import annotations

import codecs
import csv
import hashlib
import http.client
import http.cookiejar
import io
import json
import os
import re
import secrets
import socket
import ssl
import stat
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import ExitStack, contextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

MAX_RESPONSE_BYTES = 20 * 1024 * 1024  # larger answers are not search pages; stop instead of filling memory
MAX_RETRY_AFTER = 30  # seconds; a longer pause requested by the source ends the run with a saved state


def configure_utf8_stdio():
    """Keep CLI output readable when an agent captures a legacy-encoded pipe."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


class SourceError(Exception):
    """A source or checkpoint could not be read reliably."""

    def __init__(self, message, status=None, *, retryable=False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


def timestamp():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def fingerprint(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def read_json(path):
    with Path(path).expanduser().open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def atomic_bytes(path, content, *, dir_fd=None, resolve_path=True):
    path = Path(path).expanduser()
    if dir_fd is None:
        if resolve_path:
            path = path.resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
        else:
            path = path.absolute()
        fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    else:
        if path.name != str(path):
            raise ValueError("descriptor-relative output needs a file name")
        temporary = "." + path.name + "." + secrets.token_hex(16)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=dir_fd)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if dir_fd is None:
            os.replace(temporary, path)
        else:
            os.replace(temporary, path.name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
    finally:
        try:
            os.unlink(temporary, dir_fd=dir_fd)
        except FileNotFoundError:
            pass


def is_link_stat(info):
    """Include Windows junctions/reparse points, not only POSIX symbolic links."""
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def bounded_file_bytes(path, max_bytes, *, dir_fd=None, label="file", prefix_only=False):
    """Read an optional regular file, or only its bounded prefix when requested."""
    try:
        before = os.stat(path, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if is_link_stat(before) or not stat.S_ISREG(before.st_mode):
        raise ValueError(f"{label} must be a regular file, not a link or special file")
    if not prefix_only and before.st_size > max_bytes:
        raise ValueError(f"{label} exceeds the {max_bytes}-byte audit limit")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags, dir_fd=dir_fd)
    try:
        actual = os.fstat(descriptor)
        if (not stat.S_ISREG(actual.st_mode) or is_link_stat(actual)
                or (actual.st_dev, actual.st_ino) != (before.st_dev, before.st_ino)):
            raise ValueError(f"{label} changed while opening; retry with a stable regular file")
        if not prefix_only and actual.st_size > max_bytes:
            raise ValueError(f"{label} exceeds the {max_bytes}-byte audit limit")
        with os.fdopen(descriptor, "rb") as source:
            descriptor = None
            data = source.read(max_bytes if prefix_only else max_bytes + 1)
    finally:
        if descriptor is not None:
            os.close(descriptor)
    if len(data) > max_bytes:
        raise ValueError(f"{label} exceeds the {max_bytes}-byte audit limit")
    return data


def bounded_report_text(path, max_bytes, *, dir_fd=None):
    data = bounded_file_bytes(path, max_bytes, dir_fd=dir_fd, label="report")
    return None if data is None else data.decode("utf-8-sig")


@contextmanager
def checked_directory(path, *, case_roots=(), create=False):
    """Hold POSIX directory descriptors below the case or a trusted custom parent.

    The portable fallback rejects observed reparse/link entries but cannot lock
    concurrent parent replacement; use trusted output parents on those systems.
    """
    requested = Path(os.path.abspath(Path(path).expanduser()))
    try:
        if is_link_stat(requested.lstat()):
            raise ValueError("output directory must not be a link or reparse point")
    except FileNotFoundError:
        pass
    anchor, parts = None, None
    for root in case_roots:
        try:
            parts = requested.relative_to(Path(os.path.abspath(root))).parts
        except ValueError:
            continue
        anchor = Path(case_roots[-1])  # Caller already chose/canonicalized the case boundary.
        break
    if anchor is None:
        anchor, parts = requested.parent, (requested.name,)
        while not anchor.exists():
            parts = (anchor.name,) + parts
            anchor = anchor.parent
        anchor = anchor.resolve()  # Explicit custom output: parents above this boundary are trusted.
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    anchored = bool(getattr(os, "O_NOFOLLOW", 0)) and all(
        fn in os.supports_dir_fd for fn in (os.open, os.mkdir, os.stat, os.unlink)
    )
    with ExitStack() as stack:
        descriptor = None
        current = anchor
        if anchored:
            descriptor = os.open(anchor, flags)
            stack.callback(os.close, descriptor)
        elif is_link_stat(anchor.lstat()) or not anchor.is_dir():
            raise ValueError("output parent must be an ordinary directory")
        for part in parts:
            current = current / part
            if descriptor is not None:
                if create:
                    try:
                        os.mkdir(part, mode=0o700, dir_fd=descriptor)
                    except FileExistsError:
                        pass
                descriptor = os.open(part, flags, dir_fd=descriptor)
                stack.callback(os.close, descriptor)
            else:
                if create:
                    current.mkdir(mode=0o700, exist_ok=True)
                info = current.lstat()
                if is_link_stat(info) or not stat.S_ISDIR(info.st_mode):
                    raise ValueError("output directory components must not be links or special files")
        yield current, descriptor


def check_private_output(path, *, dir_fd=None, overwrite=False):
    try:
        info = os.stat(path, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        info = None
    if info is not None and (is_link_stat(info) or not stat.S_ISREG(info.st_mode) or not overwrite):
        raise FileExistsError(f"existing output preserved: {path}. Choose another path or explicit overwrite.")


def private_bytes(path, content, *, dir_fd=None, overwrite=False):
    """Write in a checked directory; never resolve a potentially changed leaf link."""
    check_private_output(path, dir_fd=dir_fd, overwrite=overwrite)
    if overwrite:
        atomic_bytes(path, content, dir_fd=dir_fd, resolve_path=False)
        return
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=dir_fd)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
    except BaseException:
        os.unlink(path, dir_fd=dir_fd)
        raise


def save_json(path, value):
    atomic_bytes(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def output_json(value, path=None):
    if path:
        save_json(path, value)
    else:
        print(json.dumps(value, ensure_ascii=False, indent=2))


def outside_skill(path):
    path = Path(path).expanduser().resolve()
    root = Path(__file__).resolve().parent.parent
    if path == root or root in path.parents:
        raise SourceError("Храните результаты исследования вне папки навыка.")
    return path


# All writers of case registers take this one lock, so two helpers cannot assign the
# same ID or drop each other's rows. The name predates register_add.py and is kept so
# a running older register_search.py still excludes newer writers.
REGISTER_LOCK = ".register-search.lock"


def register_lock(case):
    """Exclusive lock for writing any register of a case."""
    return state_lock(Path(case) / REGISTER_LOCK)


@contextmanager
def state_lock(path):
    """Exclude concurrent writers. Stale locks need an explicit local check."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise SourceError(f"Состояние занято: {path}. Проверьте процесс перед удалением lock-файла.") from exc
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)


class SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        old = urllib.parse.urlsplit(request.full_url)
        new = urllib.parse.urlsplit(new_url)
        if (old.scheme, old.netloc) != (new.scheme, new.netloc):
            raise SourceError("Источник перенаправляет на другой адрес; проверьте вход в браузере.", code)
        if code in (301, 302, 303) and request.get_method() == "POST":
            raise SourceError("Источник перенаправляет запрос; проверьте формат API и доступ.", code)
        return super().redirect_request(request, response, code, message, headers, new_url)


class SourceClient:
    """Requests stay on one source. No retries for access denial or rate limits."""

    def __init__(self, base, context=None, interval=0.4, referer=None):
        self.base = base.rstrip("/")
        self.referer = referer or self.base + "/"
        self.interval = interval
        self.last_request = 0.0
        self.cookies = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            SameOriginRedirect(), urllib.request.HTTPCookieProcessor(self.cookies),
            urllib.request.HTTPSHandler(context=context or ssl.create_default_context()),
        )

    def request(self, path, body=None, as_json=True, *, jpeg=False):
        url = self.base + path
        # The only POSTs in these helpers are source searches, never tree mutations.
        data = None if body is None else json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers = {
            "User-Agent": "ex-ussr-kinship-research/1.6 (source research)",
            "Accept": "image/jpeg" if jpeg else ("application/json" if as_json else "text/html"),
        }
        if jpeg:
            headers["Referer"] = self.referer
        if body is not None:
            headers.update({"Content-Type": "application/json", "Referer": self.referer, "Origin": self.base})
        waited = False
        for attempt in range(3):
            time.sleep(max(0, self.interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            request = urllib.request.Request(url, data=data, headers=headers)
            try:
                with self.opener.open(request, timeout=45) as response:
                    response_status = getattr(response, "status", None)
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    # Sized HTTPResponse.read() does not raise on an early EOF.
                    # Keep the byte cap while refusing a short declared-length body.
                    remaining = getattr(response, "length", None)
                    if len(raw) <= MAX_RESPONSE_BYTES and isinstance(remaining, int) and remaining > 0:
                        raise http.client.IncompleteRead(raw, remaining)
            except urllib.error.HTTPError as exc:
                # Release the error response's connection; code and headers stay available.
                # Python 3.8–3.9 cannot close an HTTPError created without a response body.
                if exc.fp is not None:
                    with suppress(OSError):  # Preserve the HTTP status if closing the connection fails.
                        exc.close()
                if exc.code in (401, 403, 429) or (jpeg and exc.code == 503):
                    raise SourceError(f"HTTP {exc.code}: запросы остановлены; проверьте доступ или лимит.", exc.code) from exc
                if exc.code not in (500, 502, 503, 504) or attempt == 2:
                    raise SourceError(f"HTTP {exc.code}: источник недоступен.", exc.code) from exc
                retry_after = (exc.headers.get("Retry-After") or "").strip() if exc.headers else ""
                if retry_after:
                    digits = retry_after.lstrip("0") or "0"
                    delay = MAX_RETRY_AFTER + 1
                    if digits.isascii() and digits.isdecimal() and len(digits) <= len(str(MAX_RETRY_AFTER)):
                        delay = int(digits)
                    if waited or delay > MAX_RETRY_AFTER:
                        raise SourceError("Источник просит повторить запрос позже; состояние сохранено.", exc.code) from exc
                    waited = True
                    time.sleep(delay)
                    continue
            except (urllib.error.URLError, TimeoutError, socket.timeout, OSError, http.client.HTTPException) as exc:
                if isinstance(exc, ssl.SSLCertVerificationError) or isinstance(getattr(exc, "reason", None), ssl.SSLCertVerificationError):
                    raise SourceError("Сертификат TLS источника не прошёл проверку; повтор не поможет, проверка TLS не отключается.") from exc
                if attempt == 2:
                    raise SourceError("Сетевая ошибка или ошибка TLS; проверьте доступ к источнику.") from exc
            else:
                try:
                    if jpeg:
                        if len(raw) > MAX_RESPONSE_BYTES or response_status != 200:
                            raise SourceError("Invalid or oversized image response.")
                        if not raw.startswith(b"\xff\xd8\xff"):
                            if raw.lstrip().startswith(b"<"):
                                raise SourceError("GWAR: вместо изображения получена страница. Проверьте доступ.", 403)
                            self._parse(raw, False)  # Detect an embedded CAPTCHA as well.
                            raise SourceError("Expected a JPEG scan.")
                        if b"\xff\xd9" not in raw[-64:]:
                            raise SourceError("Truncated JPEG scan.", retryable=True)
                        return raw
                    return self._parse(raw, as_json)
                except SourceError as exc:
                    if not exc.retryable or response_status != 200 or attempt == 2:
                        raise
            time.sleep(2 ** attempt)
        raise SourceError("Источник недоступен.")

    @staticmethod
    def _parse(raw, as_json):
        if len(raw) > MAX_RESPONSE_BYTES:
            raise SourceError(f"Ответ источника больше {MAX_RESPONSE_BYTES // (1024 * 1024)} МБ; запросы остановлены, проверьте формат API.")
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SourceError("Ответ источника не в UTF-8; проверьте формат API.") from exc
        if re.search(r'<(?:iframe|div|form)[^>]*(?:smartcaptcha|g-recaptcha|captcha-container)', content, re.IGNORECASE):
            raise SourceError("Источник показывает CAPTCHA; проверку проходит пользователь.", 403)
        if not as_json:
            return content
        if not content.strip():
            raise SourceError("Источник вернул пустой ответ; проверьте доступ к источнику.", retryable=True)
        if content.lstrip().startswith("<"):
            raise SourceError("Вместо данных получена веб-страница; проверьте вход или CAPTCHA в браузере.", 403)
        try:
            return json.loads(content)
        except ValueError as exc:
            raise SourceError("Источник вернул не JSON: возможен вход, CAPTCHA или изменение API.") from exc


def read_register(path, id_field):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or is_link_stat(info):
        raise SourceError(f"Реестр {path.name} должен быть обычным файлом в папке дела.")
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, strict=True)
            fields = reader.fieldnames
            if (not fields or id_field not in fields or len(set(fields)) != len(fields)
                    or any(not field or "\0" in field for field in fields)):
                raise SourceError(f"Некорректный реестр {path.name}.")
            rows = list(reader)
    except csv.Error as exc:
        raise SourceError(f"Повреждена строка CSV: {path.name}.") from exc
    if any(None in row or any(value is None or "\0" in value for value in row.values()) for row in rows):
        raise SourceError(f"Повреждена строка CSV: {path.name}.")
    ids = [row[id_field] for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise SourceError(f"Пустые или повторные ID в {path.name}.")
    return fields, rows


def register_format(path, *, dir_fd=None):
    """Read the first physical line ending and UTF-8 BOM, using LF for new files."""
    head = bounded_file_bytes(path, 64 * 1024, dir_fd=dir_fd, label="register", prefix_only=True) or b""
    bom = codecs.BOM_UTF8 if head.startswith(codecs.BOM_UTF8) else b""
    ending = re.search(rb"\r\n|\n|\r", head)
    return (ending.group().decode("ascii") if ending else "\n"), bom


def save_register(path, fields, rows):
    with checked_directory(path.parent, case_roots=(path.parent,)) as (directory, descriptor):
        destination = directory / path.name if descriptor is None else path.name
        line_end, bom = register_format(destination, dir_fd=descriptor)
        stream = io.StringIO(newline="")

        def write_row(line):
            # CRLF in the CSV writer quotes both CR and LF inside fields.
            # Replace only the record terminator, leaving quoted field data intact.
            return stream.write(line[:-2] + line_end)

        writer = csv.DictWriter(SimpleNamespace(write=write_row), fieldnames=fields, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)
        content = bom + stream.getvalue().encode("utf-8")
        private_bytes(destination, content, dir_fd=descriptor, overwrite=True)


def next_id(rows, field, prefix):
    numbers = [int(match.group(1)) for row in rows if (match := re.fullmatch(re.escape(prefix) + r"(\d+)", row[field]))]
    # Ширина номера берётся из реестра: в деле могут быть A-001…A-242 (3 знака),
    # в шаблоне навыка — A-0001 (4 знака). Новый ID продолжает местную нумерацию.
    width = max((len(match.group(1)) for row in rows
                 if (match := re.fullmatch(re.escape(prefix) + r"(\d+)", row[field]))), default=4)
    return f"{prefix}{max(numbers, default=0) + 1:0{width}d}"
