#!/usr/bin/env python3
"""Build the human-readable PDF report from an HTML file via headless Chrome/Chromium."""

from __future__ import annotations

import argparse
import base64
import html
import html.parser
import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

if __package__:
    from .i18n import tr
    from .research_common import bounded_file_bytes, configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder.
    from i18n import tr
    from research_common import bounded_file_bytes, configure_utf8_stdio

PLACEHOLDER_RE = re.compile(r"<[^<>\n]+>")
IMAGE_FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".gif": "GIF", ".webp": "WEBP"}
MAX_IMAGE_BYTES = 16 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
MAX_EMBEDDED_BYTES = 48 * 1024 * 1024

CHROME_NAMES = [
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "chrome",
    "msedge",
    "microsoft-edge",
]
CHROME_PATHS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

STATIC_TAGS = set(
    "html head body title meta style a abbr address area article aside b bdi bdo "
    "blockquote br caption cite code col colgroup data dd del details dfn div dl dt "
    "em figcaption figure footer h1 h2 h3 h4 h5 h6 header hgroup hr i img ins kbd "
    "li main map mark menu nav ol p pre q rp rt ruby s samp section small span "
    "strong sub summary sup table tbody td th thead time tr u ul var wbr".split()
)
ACTIVE_TAGS = {
    "script", "iframe", "frame", "frameset", "object", "embed", "applet",
    "portal", "fencedframe", "form", "input", "button", "select", "textarea",
    "base", "link",
}
PRINT_CSP = (
    "default-src 'none'; script-src 'none'; connect-src 'none'; "
    "frame-src 'none'; object-src 'none'; media-src 'none'; "
    "img-src data:; font-src data:; style-src 'unsafe-inline'; "
    "base-uri file:; form-action 'none'"
)


class VisibleText(html.parser.HTMLParser):
    """Collect text and images, rejecting active HTML and unknown placeholder tags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.chunks: list[str] = []
        self.images = []
        self.problems: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ACTIVE_TAGS:
            self.problems.append(tr("active or external HTML is not allowed: <{tag}>", tag=tag))
        elif tag not in STATIC_TAGS:
            self.problems.append(
                tr("unfilled placeholder or unsupported tag: {tag}", tag=self.get_starttag_text() or f"<{tag}>")
            )
        attributes = dict(attrs)
        if tag == "img" and any(not re.fullmatch(r"[a-z][a-z0-9_.:-]*", name) for name in attributes):
            self.problems.append(tr("invalid image attribute name"))
        if len(attributes) != len(attrs):
            self.problems.append(tr("duplicate HTML attributes are not allowed: <{tag}>", tag=tag))
        if tag == "meta" and (attributes.get("http-equiv") or "").strip().lower() == "refresh":
            self.problems.append(tr("automatic meta refresh redirect is not allowed"))
        for key, value in attrs:
            if key.startswith("on") or key in {"srcdoc", "ping", "action", "formaction", "srcset"}:
                self.problems.append(tr("active or unsupported attribute is not allowed: {name}", name=key))
            if value and PLACEHOLDER_RE.search(value):
                self.problems.append(tr("unfilled placeholder in attribute {name}: {value}", name=key, value=value))
            if key == "href" and tag in {"a", "area"} and value:
                try:
                    target = urlsplit(re.sub(r"[\x00-\x20\x7f]", "", value))
                except ValueError:
                    self.problems.append(tr("malformed link: {link}", link=value))
                    continue
                if target.scheme.lower() not in {"", "http", "https", "mailto", "file"}:
                    self.problems.append(tr("unsafe link scheme: {link}", link=value))
                elif target.scheme in {"", "file"} and (
                    target.netloc.lower() not in {"", "localhost"}
                    or network_path(unquote(target.path))
                ):
                    self.problems.append(tr("network file links are not allowed: {link}", link=value))
        if tag in ("style", "script"):
            self.skip += 1
        if tag == "img":
            self.images.append((self.getpos(), self.get_starttag_text(), attributes))

    def handle_endtag(self, tag: str) -> None:
        if tag in ("style", "script") and self.skip:
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.chunks.append(data)

    def unknown_decl(self, data: str) -> None:  # pragma: no cover - defensive
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=tr("Build a readable PDF version of the report from HTML (SKILL.md, step 12).")
    )
    parser.add_argument("--html", required=True, help=tr("report HTML file (usually <case>/report.html)"))
    parser.add_argument("--out", help=tr("PDF path; next to the HTML file by default"))
    parser.add_argument(
        "--check-only",
        action="store_true",
        help=tr("only check text and images, do not build the PDF"),
    )
    # Accepted for older invocations; presentation choices no longer block printing.
    parser.add_argument("--allow-service-ids", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--chrome", help=tr("path to Chrome, Chromium or Edge; otherwise CHROME_PATH or auto-detection")
    )
    parser.add_argument(
        "--png-dir",
        help=tr("render PDF pages to PNG for visual review (requires pypdfium2)"),
    )
    return parser.parse_args()


def network_path(value: str) -> bool:
    # Windows treats both slash styles as separators, including in device paths.
    return value.replace("\\", "/").startswith("//")


def local_path(path: Path) -> Path:
    """Check the path without resolving a link or probing a network share."""
    if network_path(str(path)):
        raise ValueError("network paths are not allowed")
    path = Path(os.path.abspath(path))
    if network_path(str(path)):
        raise ValueError("network paths are not allowed")
    if os.name != "nt":
        return path
    from ctypes import windll

    # Removable, fixed, optical and RAM drives. Exclude network and unknown drives.
    if windll.kernel32.GetDriveTypeW(str(path.anchor)) not in {2, 3, 5, 6}:
        raise ValueError("a local drive is required")
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise ValueError("linked paths are not allowed")
    return path


def image_path_for(src: str, html_path: Path) -> Path:
    target = urlsplit(src)
    if target.scheme not in {"", "file"} or (target.netloc and (
        target.scheme != "file" or target.netloc.lower() != "localhost"
    )):
        raise ValueError("expected a local image path")
    decoded = unquote(target.path)
    if network_path(decoded):
        raise ValueError("network paths are not allowed")
    value = url2pathname(target.path) if target.scheme else decoded
    if network_path(value) or (PureWindowsPath(value).drive and not Path(value).is_absolute()):
        raise ValueError("network or drive-relative paths are not allowed")
    return local_path(html_path.parent / value)


def image_data_url(path: Path, remaining: int) -> str | None:
    expected = IMAGE_FORMATS.get(path.suffix.lower())
    if expected is None:
        raise ValueError(tr("unsupported local image format"))
    data = bounded_file_bytes(path, MAX_IMAGE_BYTES, label="image")
    if data is None:
        return None
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ValueError(tr("Pillow is required to validate local images")) from exc

    # Embed a fresh raster so source metadata and trailing bytes stay out of the PDF.
    output = io.BytesIO()
    try:
        with Image.open(io.BytesIO(data), formats=[expected]) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValueError(tr("image exceeds the pixel limit"))
            with ImageOps.exif_transpose(image) as oriented:
                with oriented.convert("RGBA") as raster:
                    raster.info.clear()
                    raster.save(output, format="PNG")
    except (OSError, SyntaxError, EOFError, Image.DecompressionBombError) as exc:
        raise ValueError(tr("image could not be decoded in its declared format")) from exc
    prefix = "data:image/png;base64,"
    size = output.tell()
    if len(prefix) + 4 * ((size + 2) // 3) > remaining:
        raise ValueError(tr("embedded images exceed the PDF export size limit"))
    return prefix + base64.b64encode(output.getbuffer()).decode("ascii")


def inspect_report(source: str, html_path: Path):
    parser = VisibleText()
    parser.feed(source)
    parser.close()
    text = re.sub(r"\s+", " ", "".join(parser.chunks))

    problems = parser.problems[:]
    placeholders = sorted(set(PLACEHOLDER_RE.findall(text)))
    if placeholders:
        problems.append(tr("unfilled placeholder <…>: {placeholders}", placeholders=", ".join(placeholders[:10])))

    missing: list[str] = []
    local_images = []
    remaining = MAX_EMBEDDED_BYTES
    for position, tag, attrs in parser.images:
        src = attrs.get("src") or ""
        if not src or "<" in src:
            missing.append(src or tr("<empty src>"))
            continue
        if src.lower().startswith("data:image/"):
            continue
        try:
            image_path = image_path_for(src, html_path)
        except (ValueError, OSError):
            problems.append(tr("image must be a local file or data:image: {src}", src=src))
            continue
        try:
            data_url = image_data_url(image_path, remaining)
        except (ValueError, OSError) as exc:
            problems.append(tr("cannot embed image {src}: {error}", src=src, error=exc))
            continue
        if data_url is None:
            missing.append(src)
            continue
        remaining -= len(data_url)
        local_images.append((position, tag, attrs, data_url))
    return problems, missing, local_images


def inspect_html(source: str, html_path: Path) -> tuple[list[str], list[str]]:
    problems, missing, _ = inspect_report(source, html_path)
    return problems, missing


def embed_images(source: str, local_images) -> str:
    line_starts = [0, *(match.end() for match in re.finditer("\n", source))]
    pieces = []
    cursor = 0
    for (line, column), tag, attrs, data_url in local_images:
        start = line_starts[line - 1] + column
        pieces.append(source[cursor:start])
        attrs = {**attrs, "src": data_url}
        attributes = "".join(
            f' {name}="{html.escape(value, quote=True)}"' if value is not None else f" {name}"
            for name, value in attrs.items()
        )
        pieces.append(f"<img{attributes}>")
        cursor = start + len(tag)
    pieces.append(source[cursor:])
    return "".join(pieces)


def static_report(html_path: Path) -> str:
    """Remove only the installed viewer, never execute or whitelist report scripts."""
    source = html_path.read_text(encoding="utf-8")
    marker = '<script id="family-explorer">'
    if marker not in source:
        return source
    template = Path(__file__).resolve().parent.parent / "assets" / "report.template.html"
    try:
        _, found, tail = template.read_text(encoding="utf-8").partition(marker)
    except (OSError, UnicodeError):
        return source  # Ordinary preflight will reject active HTML.
    body, end, _ = tail.partition("</script>")
    viewer = marker + body + end
    if found and end and source.count(marker) == 1:
        return source.replace(viewer, "", 1)
    return source


def check_html(html_path: Path) -> tuple[list[str], list[str]]:
    html_path = local_path(html_path)
    return inspect_html(static_report(html_path), html_path)


def find_chrome(explicit: str | None) -> str | None:
    for candidate in (explicit, os.environ.get("CHROME_PATH")):
        if candidate:
            path = local_path(Path(candidate).expanduser())
            if path.is_file():
                return str(path)
    if os.name == "nt":
        local_apps = os.environ.get("LOCALAPPDATA")
        candidates = [Path(path) for path in CHROME_PATHS if Path(path).is_absolute()]
        if local_apps:
            candidates.extend(Path(local_apps) / suffix for suffix in (
                "Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
            ))
        # A case directory can contain a file named chrome.exe or msedge.exe.
        # Use known installation directories for automatic discovery on Windows.
        for candidate in candidates:
            path = local_path(candidate)
            if path.is_file():
                return str(path)
        return None
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    for path in CHROME_PATHS:
        if Path(path).exists():
            return path
    return None


def print_pdf(chrome: str, html_path: Path, out_path: Path) -> int:
    html_path, out_path = local_path(html_path), local_path(out_path)
    if html_path == out_path or (out_path.exists() and html_path.samefile(out_path)):
        print(tr("Error: the source HTML and the output PDF must be different files."), file=sys.stderr)
        return 2
    source = static_report(html_path)
    problems, missing, local_images = inspect_report(source, html_path)
    if problems or missing:
        print(tr("Error: the HTML failed the pre-print check: {problems}", problems="; ".join(problems + missing)),
              file=sys.stderr)
        return 1
    # The first policy is enforced before any report content is parsed. A trusted
    # local base preserves relative image paths while the temporary copy is printed.
    printable = (
        '<!doctype html>\n<meta charset="utf-8">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{html.escape(PRINT_CSP, quote=True)}">\n'
        f'<base href="{html.escape(html_path.parent.as_uri() + "/", quote=True)}">\n'
        + embed_images(source, local_images)
    )
    diagnostics = ""
    with tempfile.TemporaryDirectory(prefix=".kinship-pdf-", dir=out_path.parent) as staging:
        stage = Path(staging)
        staged_html, staged_pdf = stage / "report.html", stage / "report.pdf"
        staged_html.write_text(printable, encoding="utf-8")
        base = [
            chrome,
            "--disable-gpu",
            "--disable-background-networking",
            "--disable-extensions",
            "--disable-sync",
            "--host-resolver-rules=MAP * ~NOTFOUND",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={stage / 'profile'}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={staged_pdf}",
            staged_html.as_uri(),
        ]
        for headless in ("--headless=new", "--headless"):
            staged_pdf.unlink(missing_ok=True)
            try:
                result = subprocess.run(
                    [base[0], headless, *base[1:]],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=180,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                diagnostics = str(exc)
                continue
            diagnostics = result.stderr.decode("utf-8", "replace")[-2000:]
            if result.returncode == 0 and staged_pdf.is_file():
                data = staged_pdf.read_bytes()
                if data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF") and count_pages(staged_pdf):
                    # Staging is on the destination filesystem: a failed render
                    # never removes or truncates an existing report.
                    staged_pdf.replace(out_path)
                    return 0
        sys.stderr.write(diagnostics)
    return 3


def count_pages(pdf_path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", pdf_path.read_bytes()))


def render_png(pdf_path: Path, png_dir: Path) -> None:
    try:
        import pypdfium2 as pdfium  # type: ignore
    except ImportError:
        print(tr(
            "pypdfium2 is not installed, so pages were not rendered. Review the PDF another way "
            "(the agent's built-in PDF viewer, pdftoppm, the system viewer)."
        ))
        return
    png_dir.mkdir(parents=True, exist_ok=True)
    pdf = pdfium.PdfDocument(str(pdf_path))
    for index in range(len(pdf)):
        pdf[index].render(scale=1.3).to_pil().save(png_dir / f"page{index + 1}.png")
    print(tr("Pages rendered: {folder} ({count})", folder=png_dir, count=len(pdf)))


def main() -> int:
    args = parse_args()
    try:
        html_path = local_path(Path(args.html).expanduser())
        out_path = local_path(Path(args.out).expanduser()) if args.out else html_path.with_suffix(".pdf")
        png_dir = local_path(Path(args.png_dir).expanduser()) if args.png_dir else None
    except (ValueError, OSError) as exc:
        print(tr("Error: {error}", error=exc), file=sys.stderr)
        return 2
    if not html_path.is_file():
        print(tr("Error: file not found: {path}", path=html_path), file=sys.stderr)
        return 2

    problems, missing = check_html(html_path)
    if missing:
        print(tr("Error: images not found: {images}", images=", ".join(missing)), file=sys.stderr)
    if problems:
        print(tr("The HTML failed the check:"), file=sys.stderr)
        for problem in problems:
            print(f"- {problem}", file=sys.stderr)
    if missing or problems:
        return 1
    if args.check_only:
        print(tr("Check passed."))
        return 0

    try:
        chrome = find_chrome(args.chrome)
    except (ValueError, OSError) as exc:
        print(tr("Error: {error}", error=exc), file=sys.stderr)
        return 2
    if not chrome:
        print(
            tr("Error: Chrome, Chromium or Edge not found. Set the path with --chrome or CHROME_PATH."),
            file=sys.stderr,
        )
        return 2

    try:
        out_path = local_path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        code = print_pdf(chrome, html_path, out_path)
    except (OSError, ValueError) as exc:
        print(tr("Error: {error}", error=exc), file=sys.stderr)
        return 2
    if code:
        print(tr("Error: the browser could not print the PDF."), file=sys.stderr)
        return code

    print(tr("PDF built: {path} (pages: {pages}, {size} KB)",
             path=out_path, pages=count_pages(out_path), size=out_path.stat().st_size // 1024))
    if png_dir:
        render_png(out_path, png_dir)
    print(tr("Review every page before sending the PDF to the user (SKILL.md, step 12)."))
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    raise SystemExit(main())
