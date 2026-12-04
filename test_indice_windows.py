import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from indice_windows import MediaIndex


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / "NAS"
        self.part = self.root / "2024_10%"
        self.other = self.root / "2024_10% extra"
        self.part.mkdir(parents=True)
        self.other.mkdir()
        self.one = self.part / "uno.jpg"
        self.two = self.other / "dos.jpg"
        for path in (self.one, self.two):
            path.touch()
        self.catalog = MediaIndex(self.root, base / "local", lambda path, root: 2024 if path.suffix == ".jpg" else None)

    def test_partial_changes_only_its_subtree(self):
        self.assertEqual(self.catalog.update(), (2, 0))
        first = self.catalog.summary()
        self.one.unlink()
        self.two.unlink()
        nested = self.part / "álbum"
        nested.mkdir()
        new = nested / "tres.jpg"
        new.touch()
        original = os.scandir
        def scoped(path):
            self.assertTrue(Path(path).is_relative_to(self.part))
            return original(path)
        with patch("os.scandir", side_effect=scoped):
            self.assertEqual(self.catalog.update(self.part), (1, 1))
        self.assertEqual(self.catalog.summary()[:2], first[:2])
        self.assertEqual(self.catalog.summary()[3:], (self.part.name, 2))
        with patch("os.scandir", side_effect=AssertionError("Lectura inesperada del NAS")):
            reopened = MediaIndex(self.root, self.catalog.db.parent, self.catalog.classify)
            self.assertCountEqual(reopened.files(2024, 2024), [new, self.two])
            self.assertEqual(reopened.files(2025, 2026), [])
        self.assertEqual(self.catalog.update(), (0, 1))
        self.assertEqual(self.catalog.summary()[3:], (".", 1))
        with patch.object(self.catalog, "classify", side_effect=AssertionError("Reindexación inesperada")):
            self.assertEqual(self.catalog.update(), (0, 0))

    def test_failure_after_new_file_rolls_back_entries_and_dates(self):
        self.catalog.update()
        before = self.catalog.summary()
        self.one.unlink()
        (self.part / "alta.jpg").touch()
        nested = self.part / "ruta-inaccesible"
        nested.mkdir()
        original = os.scandir
        def denied(path):
            if Path(path) == nested:
                raise PermissionError("NAS desconectado")
            return original(path)
        with patch("os.scandir", side_effect=denied), self.assertRaises(PermissionError):
            self.catalog.update(self.part)
        self.assertEqual(self.catalog.summary(), before)
        self.assertCountEqual(self.catalog.files(), [self.one, self.two])

    def test_root_isolation_and_scope_validation(self):
        self.assertIsNone(self.catalog.summary())
        with self.assertRaises(ValueError):
            self.catalog.update(self.part)
        self.assertIsNone(self.catalog.summary())
        self.catalog.update()
        different = MediaIndex(self.other, self.catalog.db.parent, self.catalog.classify)
        self.assertIsNone(different.summary())
        with self.assertRaises(ValueError):
            different.update(self.root)
        self.assertEqual(different.update(), (1, 0))
        self.assertCountEqual(self.catalog.files(), [self.one, self.two])

    def test_empty_index_is_valid(self):
        self.one.unlink()
        self.two.unlink()
        self.assertEqual(self.catalog.update(), (0, 0))
        self.assertEqual(self.catalog.summary()[-1], 0)
        self.assertEqual(self.catalog.files(), [])
