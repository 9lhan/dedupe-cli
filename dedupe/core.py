'''Core scanning and grouping for the duplicate file finder.'''

from __future__ import annotations

import hashlib
import json
import os
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class FileEntry:
    '''A file that survived the size filter.'''

    path: Path
    size: int


@dataclass(frozen=True)
class DuplicateGroup:
    '''Files that share a size and content digest.'''

    size: int
    digest: str
    paths: tuple[Path, ...]

    @property
    def reclaimable(self) -> int:
        return self.size * (len(self.paths) - 1)


@dataclass(frozen=True)
class ScanResult:
    '''Aggregate result returned to the CLI.'''

    groups: tuple[DuplicateGroup, ...]
    files_seen: int
    bytes_seen: int

    @property
    def reclaimable(self) -> int:
        return sum(group.reclaimable for group in self.groups)


def walk_files(root: Path, follow_symlinks: bool = False) -> Iterator[Path]:
    '''Yield regular files under root without following links by default.'''
    root = Path(root).expanduser()
    if root.is_file():
        yield root
        return
    if not root.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(root, followlinks=follow_symlinks):
        if not follow_symlinks:
            dirnames[:] = [
                name
                for name in dirnames
                if not (Path(dirpath) / name).is_symlink()
            ]
        for name in filenames:
            path = Path(dirpath) / name
            if path.is_symlink() and not follow_symlinks:
                continue
            if path.is_file():
                yield path


def digest_file(path: Path, chunk_size: int = CHUNK_SIZE) -> str:
    '''Return the SHA-256 hex digest for path.'''
    hasher = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def size_candidates(
    root: Path,
    min_bytes: int = 1,
    follow_symlinks: bool = False,
) -> tuple[dict[int, list[Path]], int, int]:
    '''Bucket files by size and return buckets plus simple counters.'''
    buckets: dict[int, list[Path]] = defaultdict(list)
    files_seen = 0
    bytes_seen = 0
    for path in walk_files(root, follow_symlinks=follow_symlinks):
        try:
            stat = path.stat()
        except OSError:
            continue
        files_seen += 1
        bytes_seen += stat.st_size
        if stat.st_size >= min_bytes:
            buckets[stat.st_size].append(path)
    return buckets, files_seen, bytes_seen


def find_duplicates(
    root: Path,
    min_bytes: int = 1,
    follow_symlinks: bool = False,
) -> ScanResult:
    '''Scan root and return groups of files with identical content.'''
    buckets, files_seen, bytes_seen = size_candidates(root, min_bytes, follow_symlinks)
    groups: list[DuplicateGroup] = []
    for size, paths in buckets.items():
        if len(paths) < 2:
            continue
        by_digest: dict[str, list[Path]] = defaultdict(list)
        for path in paths:
            try:
                by_digest[digest_file(path)].append(path)
            except OSError:
                continue
        for digest, same in by_digest.items():
            if len(same) < 2:
                continue
            ordered = tuple(sorted(same, key=lambda item: str(item)))
            groups.append(DuplicateGroup(size=size, digest=digest, paths=ordered))
    groups.sort(key=lambda group: (-group.reclaimable, -group.size, str(group.paths[0])))
    return ScanResult(groups=tuple(groups), files_seen=files_seen, bytes_seen=bytes_seen)


def format_human(result: ScanResult) -> str:
    '''Render a compact report for terminal output.'''
    lines: list[str] = []
    for group in result.groups:
        count = len(group.paths)
        lines.append(
            f'{group.reclaimable} bytes reclaimable from {count} files at {group.size} bytes each'
        )
        lines.append(f'  digest {group.digest[:12]}')
        for path in group.paths:
            lines.append(f'  {path}')
    if not result.groups:
        lines.append('no duplicate groups found')
    lines.append(
        f'scanned {result.files_seen} files ({result.bytes_seen} bytes); '
        f'{len(result.groups)} groups; {result.reclaimable} bytes reclaimable'
    )
    return '\n'.join(lines)


def to_json(result: ScanResult) -> str:
    '''Render the same result as machine-readable JSON.'''
    payload = {
        'files_seen': result.files_seen,
        'bytes_seen': result.bytes_seen,
        'reclaimable': result.reclaimable,
        'groups': [
            {
                'size': group.size,
                'digest': group.digest,
                'reclaimable': group.reclaimable,
                'paths': [str(path) for path in group.paths],
            }
            for group in result.groups
        ],
    }
    return json.dumps(payload, indent=2, sort_keys=True)
