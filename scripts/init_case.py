#!/usr/bin/env python3
"""Create a portable case directory from the bundled assets."""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .research_common import atomic_bytes
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import atomic_bytes

ASSET_FILES = {
    "case-intake.template.yaml": "case-intake.yaml",
    "person-register.csv": "person-register.csv",
    "artifact-register.csv": "artifact-register.csv",
    "claims-register.csv": "claims-register.csv",
    "relationship-register.csv": "relationship-register.csv",
    "search-log.csv": "search-log.csv",
    "final-report.template.md": "final-report.md",
    "research-state.template.md": "research-state.md",
}
PHOTOS_README = "photos-readme.template.md"


def quote_yaml(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def backup_existing(case_dir: Path, names: list[str]) -> Path:
    """Скопировать файлы дела перед сбросом в новую папку init-backup-<время>/."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_dir = case_dir / f"init-backup-{stamp}"
    suffix = 1
    while True:
        try:
            backup_dir.mkdir(mode=0o700)
            break
        except FileExistsError:
            suffix += 1
            backup_dir = case_dir / f"init-backup-{stamp}-{suffix}"
    for name in names:
        shutil.copy2(case_dir / name, backup_dir / name)
        (backup_dir / name).chmod(0o600)
    return backup_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Создаёт структуру дела для исследования родственных связей."
    )
    parser.add_argument("--case-dir", required=True, help="Директория нового дела")
    parser.add_argument("--research-question", required=True, help="Главный исследовательский вопрос")
    parser.add_argument("--subject-label", default="", help="Краткая метка основного человека")
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Сбросить дело к пустым шаблонам: перезаписать анкету, реестры, отчёт и план. "
            "Прежние версии сохраняются в init-backup-<время>/; иные файлы не трогаются"
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    script_dir = Path(__file__).resolve().parent
    assets_dir = script_dir.parent / "assets"
    case_dir = Path(args.case_dir).expanduser().resolve()

    if case_dir == script_dir.parent or script_dir.parent in case_dir.parents:
        print(
            "Ошибка: храните дело вне папки навыка, например ~/kinship-cases/my-case.",
            file=sys.stderr,
        )
        return 2

    missing = [name for name in ASSET_FILES if not (assets_dir / name).is_file()]
    if missing:
        print(
            "Ошибка: в skill отсутствуют шаблоны: " + ", ".join(missing),
            file=sys.stderr,
        )
        return 2

    if case_dir.exists() and not case_dir.is_dir():
        print(f"Ошибка: {case_dir} существует и не является директорией.", file=sys.stderr)
        return 2

    case_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Reset only regular case files, never write through links into another location.
    for dest in ASSET_FILES.values():
        path = case_dir / dest
        if path.is_symlink() or (path.exists() and not path.is_file()):
            print(f"Ошибка: небезопасный целевой файл: {path}", file=sys.stderr)
            return 2
    photos_dir = case_dir / "photos"
    photos_readme = photos_dir / "README.md"
    if photos_dir.exists() and not photos_dir.is_dir():
        print("Ошибка: photos существует и не является директорией.", file=sys.stderr)
        return 2
    if (photos_dir.is_symlink() and not photos_readme.is_file()) or (photos_readme.is_symlink() and not photos_readme.exists()):
        print("Ошибка: не создавайте README фотографий через символическую ссылку.", file=sys.stderr)
        return 2
    conflicts = [dest for dest in ASSET_FILES.values() if (case_dir / dest).exists()]
    if conflicts and not args.force:
        print(
            "Ошибка: целевые файлы уже существуют: "
            + ", ".join(conflicts)
            + ". Продолжайте работу с существующим делом. Для намеренного сброса шаблонов есть --force "
            "(прежние версии сохранятся в init-backup-<время>/).",
            file=sys.stderr,
        )
        return 2

    if conflicts:
        try:
            backup_dir = backup_existing(case_dir, conflicts)
        except OSError as exc:
            print(f"Ошибка: резервная копия не завершена; сброс отменён ({exc}).", file=sys.stderr)
            return 2
        print(f"Прежние версии сохранены: {backup_dir}")

    for source_name, dest_name in ASSET_FILES.items():
        atomic_bytes(case_dir / dest_name, (assets_dir / source_name).read_bytes())

    photos_dir.mkdir(mode=0o700, exist_ok=True)
    if not photos_readme.exists() and (assets_dir / PHOTOS_README).is_file():
        atomic_bytes(photos_readme, (assets_dir / PHOTOS_README).read_bytes())

    intake_path = case_dir / "case-intake.yaml"
    text = intake_path.read_text(encoding="utf-8")
    created_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    case_id = case_dir.name
    replacements = {
        'case_id: ""': f"case_id: {quote_yaml(case_id)}",
        'created_at: ""': f"created_at: {quote_yaml(created_at)}",
        'research_question: ""': f"research_question: {quote_yaml(args.research_question)}",
        'subject_label: ""': f"subject_label: {quote_yaml(args.subject_label)}",
        '    label: ""': f"    label: {quote_yaml(args.subject_label)}",
    }
    for old, new in replacements.items():
        if old not in text:
            print(f"Ошибка: маркер шаблона не найден: {old}", file=sys.stderr)
            return 3
        text = text.replace(old, new, 1)
    atomic_bytes(intake_path, text.encode("utf-8"))

    print(f"Дело создано: {case_dir}")
    for dest_name in ASSET_FILES.values():
        print(f"- {dest_name}")
    print("- photos/README.md")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio

    configure_utf8_stdio()
    raise SystemExit(main())
