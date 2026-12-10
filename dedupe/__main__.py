'''Command-line entry point for the duplicate file finder.'''

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import find_duplicates, format_human, to_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='dedupe',
        description='Find duplicate files by size and SHA-256 digest.',
    )
    parser.add_argument('root', nargs='?', default='.', help='directory or file to scan')
    parser.add_argument(
        '--min-bytes',
        type=int,
        default=1,
        help='ignore files smaller than this many bytes',
    )
    parser.add_argument('--json', action='store_true', help='emit JSON instead of text')
    parser.add_argument(
        '--follow-symlinks',
        action='store_true',
        help='follow symlinked files and directories',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.min_bytes < 0:
        print('dedupe: --min-bytes must be zero or greater', file=sys.stderr)
        return 2
    root = Path(args.root).expanduser()
    if not root.exists():
        print(f'dedupe: no such path: {root}', file=sys.stderr)
        return 2
    result = find_duplicates(
        root,
        min_bytes=args.min_bytes,
        follow_symlinks=args.follow_symlinks,
    )
    print(to_json(result) if args.json else format_human(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
