#!/usr/bin/env python3
"""Report the cyclomatic complexity of the functions in scripts/.

The report is informational: it is printed as Markdown, and the exit status
is 0 whatever the numbers are. In CI it goes to the job summary.

    python .github/scripts/complexity_report.py [--base REV] [--head REV]

Complexity is counted by radon's rules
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
import subprocess
import sys
from collections import Counter, namedtuple
from pathlib import Path

SCRIPTS = "scripts"
RADON = "https://radon.readthedocs.io/en/latest/intro.html#cyclomatic-complexity"
GRADES = ((5, "A"), (10, "B"), (20, "C"), (30, "D"), (40, "E"))
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
MATCH = getattr(ast, "Match", ())  # Python 3.10+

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
        if isinstance(node, (ast.If, ast.IfExp, ast.Assert)):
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


def collect(files, notes):
    """Measure (filename, source) pairs; files that do not parse go to notes."""
    functions = {}
    for filename, source in files:
        try:
            functions.update(measure(source, filename))
        except SyntaxError as error:
            notes.append("`%s` was skipped: it does not parse (%s)." % (filename, error.msg))
    return functions


def git(*args):
    run = subprocess.run(("git",) + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return run.stdout.decode("utf-8")


def files_at(rev):
    """(filename, source) for scripts/ at a git revision, or in the working tree."""
    if rev is None:
        for path in sorted(Path(SCRIPTS).rglob("*.py")):
            yield path.relative_to(SCRIPTS).as_posix(), path.read_text(encoding="utf-8")
        return
    for path in git("ls-tree", "-r", "--name-only", rev, "--", SCRIPTS).splitlines():
        if path.endswith(".py"):
            yield path[len(SCRIPTS) + 1:], git("show", "%s:%s" % (rev, path))


def label(key):
    return "`%s` `%s`" % key


def changed_section(before, after):
    rows = []
    for key in set(before) | set(after):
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


def report(after, before=None, notes=()):
    out = [
        "## Complexity of `%s/`" % SCRIPTS,
        "",
        "Informational only: this report never fails the build. Cyclomatic complexity "
        "is counted by [radon's rules](%s); grades A 1–5, B 6–10, C 11–20, "
        "D 21–30, E 31–40, F 41+." % RADON,
        "",
    ]
    out += ["> " + note for note in notes] + ([""] if notes else [])
    if before is not None:
        out += changed_section(before, after)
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

    notes = []
    after = collect(files_at(args.head), notes)
    before = None
    if args.base:
        try:
            before = collect(files_at(args.base), notes)
        except subprocess.CalledProcessError:
            notes.append("Revision `%s` is not available; changes are not listed." % args.base)
    sys.stdout.write(report(after, before, notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
