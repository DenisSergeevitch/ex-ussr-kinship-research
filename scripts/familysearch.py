#!/usr/bin/env python3
"""Search names in saved FamilySearch evidence fragments."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder

from familysearch_browser import browser_import, load_json
from familysearch_gedcomx import gedcomx_import
from i18n import tr
from research_common import configure_utf8_stdio, SourceError, outside_skill, output_json


def compile_patterns(config=None, surnames=(), beacons=()):
    config = config or {}
    if not isinstance(config, dict) or set(config) - {"_comment", "surnames", "beacons"}:
        raise SourceError(tr("unknown search configuration fields; allowed: _comment, surnames, beacons"))
    definitions = []
    for layer, extra in (("surnames", surnames), ("beacons", beacons)):
        values = config.get(layer, {})
        if not isinstance(values, dict):
            raise SourceError(tr("{layer}: an object of label → expression is expected", layer=layer))
        definitions.extend((layer, label, pattern) for label, pattern in values.items())
        definitions.extend((layer, pattern, pattern) for pattern in extra)
    result, labels = [], set()
    for layer, label, pattern in definitions:
        if not isinstance(label, str) or not label.strip() or label in labels or not isinstance(pattern, str) or not pattern:
            raise SourceError(tr("empty or repeated label, or invalid expression: {label}", label=label))
        labels.add(label)
        try:
            result.append((layer, label, re.compile(pattern, re.IGNORECASE)))
        except re.error as exc:
            raise SourceError(tr("invalid Python regex for label {label}: {reason}", label=label, reason=exc)) from exc
    return result


def parser():
    root = argparse.ArgumentParser(allow_abbrev=False, description=tr(
        "FamilySearch: local search of names and text in saved index fragments."))
    commands = root.add_subparsers(dest="command", required=True)
    for name, text in (("browser-import", tr("analyze saved targeted index fragments")),
                       ("gedcomx-import", tr("analyze records saved as GedcomX JSON, e.g. read through an MCP tool"))):
        command = commands.add_parser(name, allow_abbrev=False, help=text)
        command.add_argument("files", nargs="+")
        command.add_argument("--surnames", nargs="+", default=[])
        command.add_argument("--beacons", nargs="+", default=[])
        command.add_argument("--config")
        command.add_argument("--out", help=tr("JSON outside the skill folder; stdout by default"))
        if name == "gedcomx-import":
            command.add_argument("--captured-at", help=tr("when the records were read, ISO 8601; empty by default"))
    return root


def run(args):
    target = outside_skill(args.out) if args.out else None
    if target is not None:
        inputs = list(args.files) + ([args.config] if args.config else [])
        target_exists = target.exists()
        for value in inputs:
            source = Path(value).expanduser().resolve()
            if target == source or (target_exists and source.exists() and target.samefile(source)):
                raise SourceError(tr("output must not replace a saved input or configuration file"))
    config = load_json(args.config)[1] if args.config else {}
    patterns = compile_patterns(config, args.surnames, args.beacons)
    if args.command == "gedcomx-import":
        result = gedcomx_import(args.files, patterns, args.captured_at)
    else:
        result = browser_import(args.files, patterns)
    output_json(result, target)
    return 0


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return run(args)
    except SourceError as exc:
        print(tr("Error: {message}", message=exc), file=sys.stderr)
    except OSError as exc:  # Writing --out; input files report through SourceError.
        print(tr("Error: {file}: {reason}", file=exc.filename or args.out, reason=exc.strerror or exc), file=sys.stderr)
    return 1


if __name__ == "__main__":
    configure_utf8_stdio()
    raise SystemExit(main())
