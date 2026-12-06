#!/usr/bin/env python3
"""Report the cyclomatic complexity of the functions in scripts/.

The report is informational: it is printed as Markdown, and the exit status
is 0 whatever the numbers are. In CI it goes to the job summary.

    python .github/scripts/complexity_report.py [--base REV] [--head REV]

This is a Radon-inspired AST heuristic
(https://radon.readthedocs.io/en/latest/intro.html): 1 for the function,
plus 1 for each if, elif, conditional expression, for, while, except, assert,
comprehension and comprehension `if`, 1 for the `else` of a loop or a try,
one less than the number of operands of each `and`/`or`, and 1 for each
`case` of a match except a catch-all one. Nested functions and methods are
reported on their own.

With --base, functions whose code differs between REV and the working tree
(or --head REV) are listed with their values before and after. Code is
compared as syntax trees, so changes to formatting and comments do not count.
"""

import argparse
import ast
import html
import subprocess
import sys
from collections import Counter, namedtuple
from pathlib import Path

SCRIPTS = "scripts"
RADON = "https://radon.readthedocs.io/en/latest/intro.html#cyclomatic-complexity"
GRADES = ((5, "A"), (10, "B"), (20, "C"), (30, "D"), (40, "E"))
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
MATCH = getattr(ast, "Match", ())  # Python 3.10+
MAX_SOURCE_BYTES = 2 * 1024 * 1024  # Bound this advisory parser, not repository policy.

Function = namedtuple("Function", "complexity lines code")


def grade(value):
    return next((letter for limit, letter in GRADES if value <= limit), "F")


def complexity(func):
    """Complexity of one function's body, without its nested functions."""
    total = 1
    stack = list(func.body)
    while stack:
        node = stack.pop()
        if isinstance(node, FUNCTIONS + (ast.ClassDef,)):
            continue
        if isinstance(node, ast.Assert):
            total += 1
            continue  # Radon counts the assertion, not its condition's boolean operators.
        if isinstance(node, (ast.If, ast.IfExp)):
            total += 1
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            total += 1 + bool(node.orelse)
        elif isinstance(node, ast.Try):
            total += len(node.handlers) + bool(node.orelse)
        elif isinstance(node, ast.BoolOp):
            total += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            total += 1 + len(node.ifs)
        elif isinstance(node, MATCH):
            total += len(node.cases) - any(
                isinstance(case.pattern, ast.MatchAs) and case.pattern.pattern is None
                for case in node.cases
            )
        stack.extend(ast.iter_child_nodes(node))
    return total


def measure(source, filename):
    """Map (filename, qualified name) to a Function for each function in source."""
    result = {}

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, FUNCTIONS):
                name = prefix + child.name
                key, copy = (filename, name), 2
                while key in result:  # the same name defined twice
                    key, copy = (filename, "%s#%d" % (name, copy)), copy + 1
                lines = child.end_lineno - child.lineno + 1
                result[key] = Function(complexity(child), lines, ast.dump(child))
                visit(child, name + ".")
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")
            else:
                visit(child, prefix)

    visit(ast.parse(source, filename), "")
    return result


def inline(value):
    text = html.escape(str(value)).replace("\r", r"\r").replace("\n", r"\n")
    for symbol in "|`*_[]\\":
        text = text.replace(symbol, "&#%d;" % ord(symbol))
    return "<code>%s</code>" % text


def skipped_file(filename, reason, notes, skipped):
    notes.append("%s was skipped: %s." % (inline(filename), reason))
    skipped.add(filename)


def collect(files, notes, skipped=None):
    """Measure (filename, source) pairs; files that do not parse go to notes."""
    functions = {}
    if skipped is None:
        skipped = set()
    for filename, source in files:
        try:
            functions.update(measure(source, filename))
        except SyntaxError as error:
            skipped_file(filename, "it does not parse (%s)" % inline(error.msg), notes, skipped)
        except (ValueError, RecursionError, MemoryError):
            skipped_file(filename, "the parser could not safely analyze it", notes, skipped)
    return functions


def git(*args):
    run = subprocess.run(("git",) + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    return run.stdout


def files_at(rev, notes, skipped):
    """(filename, source) for scripts/ at a git revision, or in the working tree."""
    if rev is None:
        for path in sorted(Path(SCRIPTS).rglob("*.py")):
            filename = path.relative_to(SCRIPTS).as_posix()
            try:
                if path.is_symlink() or not path.is_file():
                    skipped_file(filename, "not a regular source file", notes, skipped)
                    continue
                with path.open("rb") as handle:
                    source = handle.read(MAX_SOURCE_BYTES + 1)
            except OSError:
                skipped_file(filename, "its source could not be read", notes, skipped)
                continue
            if len(source) > MAX_SOURCE_BYTES:
                skipped_file(filename, "source exceeds the advisory parser's size limit", notes, skipped)
                continue
            yield filename, source  # ast.parse honors Python's declared source encoding.
        return
    for entry in git("ls-tree", "-r", "-l", "-z", rev, "--", SCRIPTS).split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        if not path.endswith(b".py"):
            continue
        filename = path[len(SCRIPTS) + 1:].decode("utf-8", "backslashreplace")
        mode, kind, oid, size = metadata.split()
        if mode not in (b"100644", b"100755") or kind != b"blob" or int(size) > MAX_SOURCE_BYTES:
            skipped_file(filename, "not a regular source file within the advisory parser's size limit", notes, skipped)
            continue
        try:
            source = git("cat-file", "blob", oid.decode("ascii"))
        except (OSError, subprocess.SubprocessError):
            skipped_file(filename, "its source could not be read", notes, skipped)
            continue
        yield filename, source


def label(key):
    return "%s %s" % (inline(key[0]), inline(key[1]))


def changed_section(before, after, skipped=()):
    rows = []
    for key in set(before) | set(after):
        if key[0] in skipped:
            continue  # An unreadable side does not prove a function was added or removed.
        old, new = before.get(key), after.get(key)
        if old and new and old.code == new.code:
            continue
        if old and new:
            group, change = 0, new.complexity - old.complexity
            value = "%d → %d" % (old.complexity, new.complexity)
            if change:
                value += " (%s%d)" % ("+" if change > 0 else "−", abs(change))
            lines = "%d → %d" % (old.lines, new.lines)
        elif new:
            group, change = 1, new.complexity
            value, lines = "new, %d" % new.complexity, "%d" % new.lines
        else:
            group, change = 2, -old.complexity
            value, lines = "removed, was %d" % old.complexity, "was %d" % old.lines
        # Changed functions first, largest increase first; then new; then removed.
        rows.append((group, -change, key, value, lines))

    out = ["### Functions changed by this pull request", ""]
    if not rows:
        if skipped:
            return out + ["No changes among comparable functions; skipped files are not compared.", ""]
        return out + ["No function in `%s/` changed." % SCRIPTS, ""]
    out += ["| Function | Complexity | Lines |", "|---|---:|---:|"]
    out += ["| %s | %s | %s |" % (label(key), value, lines) for _, _, key, value, lines in sorted(rows)]
    return out + [""]


def summary_line(functions):
    counts = Counter(grade(f.complexity) for f in functions.values())
    mean = sum(f.complexity for f in functions.values()) / max(len(functions), 1)
    grades = ", ".join("%s %d" % (letter, counts[letter]) for letter in "ABCDEF")
    return "%d functions, mean %.1f; by grade: %s." % (len(functions), mean, grades)


def table(rows):
    out = ["| Complexity | Grade | Lines | Function |", "|---:|:---:|---:|---|"]
    return out + ["| %d | %s | %d | %s |" % (f.complexity, grade(f.complexity), f.lines, label(key))
                  for key, f in rows]


def report(after, before=None, notes=(), skipped=()):
    out = [
        "## Complexity of `%s/`" % SCRIPTS,
        "",
        "Informational only: metric values never fail the build. This "
        "[Radon-inspired](%s) AST heuristic uses grades A 1–5, B 6–10, C 11–20, "
        "D 21–30, E 31–40, F 41+." % RADON,
        "",
    ]
    out += ["> " + note for note in notes] + ([""] if notes else [])
    if skipped:
        out += ["Totals exclude skipped files; files skipped on either side are excluded from the comparison.", ""]
    if before is not None:
        out += changed_section(before, after, skipped)
    out += ["### All functions", "", "Now: " + summary_line(after)]
    if before is not None:
        out[-1] += "  \nBefore: " + summary_line(before)
    ranked = sorted(after.items(), key=lambda item: (-item[1].complexity, item[0]))
    out += ["", "Largest:", ""] + table(ranked[:10])
    out += ["", "<details><summary>All %d functions</summary>" % len(ranked), ""]
    return "\n".join(out + table(ranked) + ["", "</details>"]) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", metavar="REV", help="list the functions changed since REV")
    parser.add_argument("--head", metavar="REV", help="measure REV instead of the working tree")
    args = parser.parse_args(argv)

    notes, skipped = [], set()
    try:
        after = collect(files_at(args.head, notes, skipped), notes, skipped)
    except (OSError, subprocess.SubprocessError, ValueError):
        sys.stdout.write("## Complexity report unavailable\n\nThe requested source tree could not be read. No metrics were evaluated.\n")
        return 0
    before = None
    if args.base:
        try:
            before = collect(files_at(args.base, notes, skipped), notes, skipped)
        except (OSError, subprocess.SubprocessError, ValueError):
            notes.append("Revision %s is not available; changes are not listed." % inline(args.base))
    sys.stdout.write(report(after, before, notes, skipped))
    return 0


if __name__ == "__main__":
    # Keep local Windows pipe output readable without importing measured code.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
