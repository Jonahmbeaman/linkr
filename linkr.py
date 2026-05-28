"""linkr — a small CLI bookmark manager with tags and substring search.

Storage is a single JSON file at ~/.linkr/bookmarks.json (override with
LINKR_STORE for tests or alternative locations). All commands are
composable and exit with a non-zero code on user-facing errors.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence


DEFAULT_STORE = Path.home() / ".linkr" / "bookmarks.json"


def _store_path() -> Path:
    """Return the bookmarks file path, respecting LINKR_STORE override."""
    override = os.environ.get("LINKR_STORE")
    return Path(override) if override else DEFAULT_STORE


@dataclass
class Bookmark:
    url: str
    title: str = ""
    tags: list[str] = field(default_factory=list)
    added_at: str = ""


def load_bookmarks() -> list[Bookmark]:
    """Load bookmarks from disk. Returns [] when the store does not exist yet."""
    path = _store_path()
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise RuntimeError(f"bookmarks file is corrupt at {path}: {e}") from e
    return [Bookmark(**item) for item in raw]


def save_bookmarks(bookmarks: list[Bookmark]) -> None:
    """Persist bookmarks to disk, creating parent dirs as needed."""
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([asdict(b) for b in bookmarks], indent=2))


def _parse_tags(raw: str | None) -> list[str]:
    """Comma-separated string -> normalized, deduped, lowercase tag list."""
    if not raw:
        return []
    seen: list[str] = []
    for piece in raw.split(","):
        t = piece.strip().lower()
        if t and t not in seen:
            seen.append(t)
    return seen


def _format_line(idx: int, b: Bookmark) -> str:
    title = b.title or "(no title)"
    tags = f" [{', '.join(b.tags)}]" if b.tags else ""
    return f"{idx}. {title}{tags}\n   {b.url}"


def cmd_add(args: argparse.Namespace) -> int:
    bookmarks = load_bookmarks()
    for existing in bookmarks:
        if existing.url == args.url:
            print(f"already saved: {args.url}", file=sys.stderr)
            return 1
    bm = Bookmark(
        url=args.url,
        title=args.title or "",
        tags=_parse_tags(args.tags),
        added_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    bookmarks.append(bm)
    save_bookmarks(bookmarks)
    print(f"added: {bm.url}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    bookmarks = load_bookmarks()
    if not bookmarks:
        print("no bookmarks yet — try `linkr add <url>`")
        return 0
    for i, b in enumerate(bookmarks, start=1):
        print(_format_line(i, b))
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    term = args.term.lower()
    bookmarks = load_bookmarks()
    matches = [
        (i, b)
        for i, b in enumerate(bookmarks, start=1)
        if term in b.title.lower() or term in b.url.lower()
    ]
    if not matches:
        print(f"no matches for: {args.term}")
        return 0
    for i, b in matches:
        print(_format_line(i, b))
    return 0


def cmd_tag(args: argparse.Namespace) -> int:
    bookmarks = load_bookmarks()
    idx = args.id - 1
    if idx < 0 or idx >= len(bookmarks):
        print(f"no bookmark with id {args.id}", file=sys.stderr)
        return 1
    tag = args.tag.strip().lower()
    if not tag:
        print("tag must not be empty", file=sys.stderr)
        return 1
    if tag in bookmarks[idx].tags:
        print(f"already tagged: {tag}")
        return 0
    bookmarks[idx].tags.append(tag)
    save_bookmarks(bookmarks)
    print(f"tagged {args.id}: {tag}")
    return 0


def cmd_filter(args: argparse.Namespace) -> int:
    target = args.tag.strip().lower()
    bookmarks = load_bookmarks()
    matches = [
        (i, b)
        for i, b in enumerate(bookmarks, start=1)
        if target in b.tags
    ]
    if not matches:
        print(f"no bookmarks tagged: {args.tag}")
        return 0
    for i, b in matches:
        print(_format_line(i, b))
    return 0


def cmd_rm(args: argparse.Namespace) -> int:
    bookmarks = load_bookmarks()
    idx = args.id - 1
    if idx < 0 or idx >= len(bookmarks):
        print(f"no bookmark with id {args.id}", file=sys.stderr)
        return 1
    removed = bookmarks.pop(idx)
    save_bookmarks(bookmarks)
    print(f"removed: {removed.url}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="linkr",
        description="A small CLI bookmark manager with tags and substring search.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="save a new bookmark")
    p_add.add_argument("url")
    p_add.add_argument("--title", default="", help="optional human-readable title")
    p_add.add_argument("--tags", default="", help="comma-separated tags")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="show all bookmarks")
    p_list.set_defaults(func=cmd_list)

    p_search = sub.add_parser("search", help="substring match against title or URL")
    p_search.add_argument("term")
    p_search.set_defaults(func=cmd_search)

    p_tag = sub.add_parser("tag", help="add a tag to a bookmark by id")
    p_tag.add_argument("id", type=int)
    p_tag.add_argument("tag")
    p_tag.set_defaults(func=cmd_tag)

    p_filter = sub.add_parser("filter", help="show only bookmarks with a given tag")
    p_filter.add_argument("--tag", required=True)
    p_filter.set_defaults(func=cmd_filter)

    p_rm = sub.add_parser("rm", help="remove a bookmark by id")
    p_rm.add_argument("id", type=int)
    p_rm.set_defaults(func=cmd_rm)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def main_cli() -> None:
    """Entry point for the `linkr` console script."""
    sys.exit(main())


if __name__ == "__main__":
    sys.exit(main())
