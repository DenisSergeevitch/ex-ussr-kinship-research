#!/usr/bin/env python3
"""Check whether source sites are reachable and classify the likely cause of a failure.

One light request per domain: DNS, TCP, TLS (with ordinary certificate
verification), then HTTP GET of the home page or the given page. It keeps
certificate verification on, does not pass CAPTCHA or sign in and does not
disguise itself as a browser. The verdict names the failure stage as a
hypothesis for choosing the next step (`references/browser-and-captcha.md`,
§6, "Failure stage"); a timeout alone does not establish geoblocking.

Examples:
    python scripts/probe_access.py rusneb.ru spbarchives.ru https://visz.nlr.ru/blockade
    python scripts/probe_access.py --file domains.txt --case-dir ~/kinship-cases/case --markdown access-status.md
"""

from __future__ import annotations

import argparse
import csv
import json
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder

from i18n import tr
from research_common import SourceError, configure_utf8_stdio, outside_skill, timestamp

USER_AGENT = "ex-ussr-kinship-research/probe (access check)"

# Block-page markers in the response body (lower case).
BOT_MARKERS = ("just a moment", "cf-chl", "challenge-platform", "verify you are human", "turnstile",
               "проверка безопасности", "я не робот", "nobots", "human verification", "вы не робот",
               "please enable javascript and cookies")
GEO_MARKERS = ("отключите vpn", "access from your country", "доступ из вашей страны",
               "not available in your country", "недоступен в вашем регионе")
LOGIN_MARKERS = ("войти", "вход через есиа", "sign in", "log in")


def _advice():
    """Advice per verdict in the user's language."""
    return {
        "ok": tr("reachable"),
        "dns": tr("name does not resolve: find the official domain (the site may have moved)"),
        "timeout": tr("no TCP connection: cause not established; record time and stage, use permitted alternatives, retry on new grounds"),
        "reset": tr("connection reset: cause not established; record the stage and use permitted alternatives"),
        "refused": tr("connection refused: site down or port closed"),
        "untrusted_ca": tr("certificate from an unknown CA: keep verification on; see browser-and-captcha.md §6, \"Failure stage\""),
        "tls_error": tr("TLS handshake failed: cause not established; try in a browser"),
        "geo_block": tr("the site states a country restriction: do not bypass it; use permitted alternatives (browser-and-captcha.md §6)"),
        "bot_check": tr("bot protection: open in an ordinary browser; any human step is the user's"),
        "login": tr("sign-in required: the user signs in"),
        "http_error": tr("HTTP error: see the code; retry later or in a browser"),
        "scripts_refused": tr("the site answers 401/403 to a script: check in a browser without disguising headers"),
    }


ADVICE = _advice()


def normalize(target):
    target = target.strip()
    if not target or target.startswith("#"):
        return None
    if "://" not in target:
        target = "https://" + target
    parts = urllib.parse.urlsplit(target)
    if not parts.hostname:
        return None
    return target if parts.path not in ("", None) else target + "/"


def classify_body(status, body):
    text = body.lower()
    if any(marker in text for marker in GEO_MARKERS):
        return "geo_block"
    if any(marker in text for marker in BOT_MARKERS):
        return "bot_check"
    if status in (401, 403):
        return "scripts_refused"
    if status >= 400:
        return "http_error"
    return "ok"


def classify_exception(exc):
    text = str(exc).lower()
    if isinstance(exc, socket.gaierror) or "name or service not known" in text or "nodename nor servname" in text:
        return "dns"
    if isinstance(exc, ssl.SSLCertVerificationError) or "certificate verify failed" in text or "local issuer" in text:
        return "untrusted_ca"
    if isinstance(exc, ssl.SSLError):
        return "tls_error"
    if isinstance(exc, (socket.timeout, TimeoutError)) or "timed out" in text:
        return "timeout"
    if isinstance(exc, ConnectionRefusedError) or "refused" in text:
        return "refused"
    if isinstance(exc, ConnectionResetError) or "reset" in text or "eof occurred" in text:
        return "reset"
    return "tls_error" if "ssl" in text else "timeout"


def probe(url, timeout=12.0):
    parts = urllib.parse.urlsplit(url)
    host, port = parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)
    result = {"target": url, "host": host, "checked_at": timestamp(), "stage": "dns", "status": None}
    try:
        socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        result["stage"] = "tcp"
        with socket.create_connection((host, port), timeout=timeout) as sock:
            if parts.scheme == "https":
                result["stage"] = "tls"
                context = ssl.create_default_context()
                with context.wrap_socket(sock, server_hostname=host):
                    pass
        result["stage"] = "http"
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status = response.status
                body = response.read(65536).decode("utf-8", "replace")
                final = response.geturl()
        except urllib.error.HTTPError as exc:
            status = exc.code
            body = exc.read(65536).decode("utf-8", "replace") if exc.fp else ""
            final = url
        result["status"] = status
        verdict = classify_body(status, body)
        if verdict == "ok" and final.rstrip("/") != url.rstrip("/"):
            result["redirect"] = final
            if any(marker in final.lower() for marker in ("login", "signin", "auth", "esia")):
                verdict = "login"
        result["verdict"] = verdict
    except Exception as exc:  # noqa: BLE001 - any network error becomes a verdict, not a crash
        result["verdict"] = classify_exception(exc)
        result["error"] = f"{type(exc).__name__}: {exc}"[:200]
    result["advice"] = ADVICE[result["verdict"]]
    return result


def append_search_log(case, results):
    path = case / "search-log.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields, rows = reader.fieldnames, list(reader)
    numbers = [int(r["search_id"][2:]) for r in rows if r.get("search_id", "").startswith("S-") and r["search_id"][2:].isdigit()]
    start = max(numbers, default=0) + 1
    summary = "; ".join(f"{r['host']}={r['verdict']}" for r in results)
    blocked = [r for r in results if r["verdict"] != "ok"]
    row = {field: "" for field in fields}
    row.update({
        "search_id": f"S-{start:04d}", "timestamp": results[0]["checked_at"] if results else timestamp(),
        "research_goal": tr("source access check"), "query": " ".join(r["target"] for r in results),
        "source_or_domain": "probe_access.py", "result_status": "ok" if not blocked else "partial",
        "blocker": summary[:900], "captcha_attempts": "0",
        "next_step": tr("see browser-and-captcha.md §6") if blocked else "",
    })
    with path.open("a", encoding="utf-8", newline="") as handle:
        csv.DictWriter(handle, fieldnames=fields).writerow(row)
    return row["search_id"]


def markdown(results):
    lines = ["| " + " | ".join((tr("Site"), tr("Verdict"), "HTTP", tr("Next step"))) + " |", "|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['target']} | {r['verdict']} | {r.get('status') or '—'} | {r['advice']} |")
    return "\n".join(lines) + "\n"


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("targets", nargs="*", help=tr("domains or URLs"))
    parser.add_argument("--file", help=tr("file with domains/URLs, one per line; # starts a comment"))
    parser.add_argument("--timeout", type=float, default=12.0)
    parser.add_argument("--case-dir", help=tr("append one summary row to the case search-log.csv"))
    parser.add_argument("--markdown", help=tr("save the summary table to a Markdown file"))
    args = parser.parse_args()
    raw = list(args.targets)
    if args.file:
        raw += Path(args.file).expanduser().read_text(encoding="utf-8").splitlines()
    targets = [t for t in (normalize(x) for x in raw) if t]
    if not targets:
        parser.error(tr("give at least one domain or URL"))
    results = [probe(t, args.timeout) for t in dict.fromkeys(targets)]
    output = {"results": results}
    try:
        if args.case_dir:
            output["search_id"] = append_search_log(outside_skill(args.case_dir), results)
        if args.markdown:
            path = Path(args.markdown).expanduser()
            outside_skill(path)
            path.write_text("# " + tr("Source access ({time})", time=results[0]["checked_at"]) + "\n\n" + markdown(results), encoding="utf-8")
    except (SourceError, OSError) as exc:
        print(tr("Write error: {message}", message=exc), file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
