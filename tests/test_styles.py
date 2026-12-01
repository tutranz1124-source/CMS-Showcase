"""Verify the ordered CSS sources and committed runtime bundle stay in sync."""
import tempfile
import unittest
from pathlib import Path

from scripts.build_styles import PARTS, SOURCE_DIR, OUTPUT, compose, check
from scripts.build_pages import build


class StylesTests(unittest.TestCase):
    def test_committed_bundle_and_static_package(self):
        data = check()
        self.assertEqual(data, OUTPUT.read_bytes())
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "site"
            build(destination)
            self.assertEqual((destination / "styles.css").read_bytes(), data)
            self.assertFalse((destination / "styles").exists())

    def test_order_and_stale_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sources = root / "styles"
            sources.mkdir()
            for index, name in enumerate(PARTS):
                (sources / name).write_bytes(f"/* section {index} */\n".encode())
            expected = b"".join(f"/* section {i} */\n".encode() for i in range(len(PARTS)))
            self.assertEqual(compose(sources), expected)
            out = root / "styles.css"
            out.write_bytes(expected)
            self.assertEqual(check(out, sources), expected)
            (sources / PARTS[0]).write_bytes(b"/* edited */\n")
            with self.assertRaisesRegex(ValueError, "stale"):
                check(out, sources)
            (sources / "unexpected.css").write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "Unexpected or missing"):
                compose(sources)
            (sources / "unexpected.css").unlink()
            (sources / PARTS[-1]).unlink()
            with self.assertRaisesRegex(ValueError, "Unexpected or missing"):
                compose(sources)
