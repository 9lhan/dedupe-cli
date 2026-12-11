import json
import tempfile
import unittest
from pathlib import Path

from dedupe.core import find_duplicates, to_json


class DedupeCoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def write(self, relative: str, data: bytes) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_groups_identical_content(self) -> None:
        first = self.write('a.zone', b'alpha' * 100)
        second = self.write('nested/b.zone', b'alpha' * 100)
        self.write('c.zone', b'beta' * 100)
        result = find_duplicates(self.root, min_bytes=1)
        self.assertEqual(len(result.groups), 1)
        group = result.groups[0]
        self.assertEqual(set(group.paths), {first, second})
        self.assertEqual(group.reclaimable, len(b'alpha' * 100))

    def test_min_bytes_filters_small_files(self) -> None:
        self.write('a.zone', b'x')
        self.write('b.zone', b'x')
        result = find_duplicates(self.root, min_bytes=10)
        self.assertEqual(result.groups, ())

    def test_same_size_different_content_is_not_a_group(self) -> None:
        self.write('a.zone', b'aaaa')
        self.write('b.zone', b'bbbb')
        result = find_duplicates(self.root, min_bytes=1)
        self.assertEqual(result.groups, ())

    def test_json_shape(self) -> None:
        self.write('a.zone', b'same')
        self.write('b.zone', b'same')
        result = find_duplicates(self.root, min_bytes=1)
        payload = json.loads(to_json(result))
        self.assertEqual(payload['reclaimable'], 4)
        self.assertEqual(len(payload['groups']), 1)
        self.assertEqual(len(payload['groups'][0]['paths']), 2)

    def test_file_root_is_accepted(self) -> None:
        target = self.write('single.zone', b'single')
        result = find_duplicates(target, min_bytes=1)
        self.assertEqual(result.files_seen, 1)
        self.assertEqual(result.groups, ())


if __name__ == '__main__':
    unittest.main()
