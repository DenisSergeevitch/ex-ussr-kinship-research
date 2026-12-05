"""Translate script messages. English is the source text and the fallback.

The language comes from KINSHIP_LANG, then the POSIX locale variables
(LC_ALL, LC_MESSAGES, LANG), then the Windows display language. A language
is supported when ``locales/<code>.json`` exists next to this file; it maps
each English message to its translation with the same ``{name}`` fields.
"""

from __future__ import annotations

import json
import locale
import os
from functools import lru_cache
from pathlib import Path

LOCALES = Path(__file__).resolve().parent / "locales"
OVERRIDE = "KINSHIP_LANG"
DEFAULT = "en"


def supported(value: str) -> str:
    """Map a locale name such as ``ru_RU.UTF-8`` or ``uk-UA`` to a catalog code."""
    code = value.split(":")[0].split(".")[0].split("@")[0].replace("-", "_").split("_")[0].lower()
    if code != DEFAULT and code.isalpha() and (LOCALES / f"{code}.json").is_file():
        return code
    return DEFAULT


def windows_language() -> str | None:
    """The Windows display language; consoles there rarely set LANG."""
    if os.name != "nt":
        return None
    try:
        import ctypes

        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return None
    return locale.windows_locale.get(lcid)


def language(environ=None) -> str:
    environ = os.environ if environ is None else environ
    override = environ.get(OVERRIDE, "").strip()
    if override:
        return supported(override)
    # As in gettext, the first non-empty variable decides; C and POSIX mean English.
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = environ.get(name, "").strip()
        if value:
            return supported(value)
    return supported(windows_language() or DEFAULT)


@lru_cache(maxsize=None)
def catalog(code: str) -> dict:
    if code == DEFAULT:
        return {}
    try:
        with (LOCALES / f"{code}.json").open(encoding="utf-8") as handle:
            messages = json.load(handle)
    except (OSError, ValueError):
        return {}
    return messages if isinstance(messages, dict) else {}


def tr(message: str, /, **fields: object) -> str:
    """Translate ``message`` and fill its ``{name}`` fields (a field may be named ``message``)."""
    text = catalog(language()).get(message, message)
    return text.format(**fields) if fields else text
