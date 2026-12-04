import importlib.machinery
import importlib.util
import os
from pathlib import Path
import queue
import tempfile
import time
import unittest
from unittest.mock import patch

from indice_windows import MediaIndex


loader = importlib.machinery.SourceFileLoader("presentador_windows", str(Path(__file__).with_name("presentador_fotos_windows.pyw")))
spec = importlib.util.spec_from_loader(loader.name, loader)
app = importlib.util.module_from_spec(spec)
loader.exec_module(app)


class PhotoTests(unittest.TestCase):
    def test_cached_playback_and_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fotos"
            folder = root / "2019"
            folder.mkdir(parents=True)
            selected = folder / "uno ENC.jpg"
            for name in (selected.name, "normal.jpg", "20260103 copia.png", "ENC.mov"):
                (folder / name).touch()
            with patch.object(app, "INDEX_DIR", Path(tmp) / "indices"):
                catalog = MediaIndex(root, app.INDEX_DIR, app.classify_photo)
                self.assertEqual(catalog.update(), (2, 0))
                receiver = type("Receiver", (), {"scan_queue": queue.Queue()})()
                with patch.object(app, "scan_year", side_effect=AssertionError("No debe enumerar el NAS")):
                    app.App.scan(receiver, root, 2019, 2019, {})
                self.assertEqual(receiver.scan_queue.get_nowait()[:2], ("batch", [selected]))
                self.assertEqual(receiver.scan_queue.get_nowait()[0], "done")

    @unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Requiere escritorio")
    def test_index_buttons_and_real_photo(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fotos"
            root.mkdir()
            Image.new("RGB", (8, 8)).save(root / "20190101_ENC.jpg")
            with patch.object(app, "INDEX_DIR", Path(tmp) / "local"), patch.object(app, "CONFIG", Path(tmp) / "prefs.json"):
                window = app.App()
                try:
                    window.source.set(str(root))
                    window.index.all_button.invoke()
                    deadline = time.monotonic() + 10
                    while window.index.busy and time.monotonic() < deadline:
                        window.update()
                        time.sleep(.02)
                    self.assertIn("Añadidos: 1", window.index.notice.cget("text"))
                    window.mode.set("Una foto")
                    window.start_button.invoke()
                    while window.slideshow is None and time.monotonic() < deadline:
                        window.update()
                        time.sleep(.02)
                    self.assertIsNotNone(window.slideshow)
                    window.slideshow.show_next()
                    self.assertTrue(window.slideshow.images[0])
                    window.slideshow.close()
                finally:
                    window.destroy()
