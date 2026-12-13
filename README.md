# dedupe-cli

Find duplicate files under a directory, group them by size and SHA-256 digest, and report reclaimable bytes. It is a single stdlib-only Python package, so you can run it without installing anything.

## Quick start

```sh
git clone https://github.com/9lhan/dedupe-cli.git
cd dedupe-cli
python -m dedupe ~/Downloads --min-bytes 4096
```

The scanner walks the path, filters files below `--min-bytes`, buckets the rest by size, and only hashes files that share a size with another file. That keeps a normal Downloads folder fast.

## Flags

| Flag | Default | What it does |
| --- | --- | --- |
| `root` | `.` | Directory or single file to scan. |
| `--min-bytes` | `1` | Skip files smaller than this many bytes. |
| `--json` | off | Print the report as JSON instead of text. |
| `--follow-symlinks` | off | Follow symlinked files and directories. Off avoids loops. |
| `--help` | n/a | Show argparse help and exit 0. |

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Scan completed, even when no duplicates were found. |
| `2` | Bad arguments, negative `--min-bytes`, or missing root path. |

## Sample output

Scanning a small DNS zone backup folder:

```text
$ python -m dedupe ~/zones --min-bytes 4096
8192 bytes reclaimable from 2 files at 4096 bytes each
  digest 7c2d4e8a91b0
  /home/me/zones/example.com.zone
  /home/me/zones/backup/example.com.zone
scanned 14 files (57344 bytes); 1 groups; 8192 bytes reclaimable
```

Use `--json` when another script needs the same data:

```sh
python -m dedupe ~/zones --min-bytes 4096 --json
```

## Tests

```sh
python -m unittest discover -s tests
```

The tests use temporary directories and cover grouping, the minimum-size filter, same-size files with different content, and the JSON shape.

## Limits

The scanner reads candidate files in 1 MiB chunks and stores only paths and digests in memory. It does not delete anything; reclaiming space is a manual step after you inspect the report. Hard links are treated as separate paths, so review groups before removing files.
