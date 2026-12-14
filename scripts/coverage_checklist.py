#!/usr/bin/env python3
"""List coverage topics or read selected checklists from source-strategy.md."""

import argparse
import re
import sys
from pathlib import Path

if __package__:
    from .research_common import configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio

GUIDE = Path(__file__).resolve().parents[1] / "references" / "source-strategy.md"


def checklists(text):
    """Keep the original instructions, including any nested headings."""
    section = next((s for s in re.split(r"(?m)(?=^## )", text)
                    if s.startswith("## 12. Coverage checklists")), None)
    if not section:
        raise ValueError("coverage section missing")
    intro, *blocks = re.split(r"(?m)(?=^### )", section)
    if len(blocks) < 2 or not blocks[0].startswith("### General checks\n"):
        raise ValueError("expected general checks followed by topic headings")
    topics = [(block.splitlines()[0][4:], block) for block in blocks[1:]]
    return intro + blocks[0], topics


def select(text, prefixes):
    common, topics = checklists(text)
    if not prefixes:
        return "".join(title + "\n" for title, _ in topics)
    selected = set()
    for prefix in prefixes:
        key = prefix.strip().casefold()
        matches = [title for title, _ in topics if key and title.casefold().startswith(key)]
        if len(matches) != 1:
            raise ValueError(f"unknown or ambiguous prefix {prefix!r}. Run without arguments to list topics")
        selected.add(matches[0])
    return common + "".join(block for title, block in topics if title in selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topics", nargs="*", help="unique heading prefixes, e.g. parish revision")
    args = parser.parse_args()
    try:
        print(select(GUIDE.read_text(encoding="utf-8"), args.topics), end="")
    except (OSError, ValueError) as exc:
        parser.error(f"{exc}. Read source-strategy.md §12 directly")


if __name__ == "__main__":
    configure_utf8_stdio()
    main()
