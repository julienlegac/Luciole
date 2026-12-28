# SPDX-License-Identifier: GPL-3.0-only
import json, tempfile, unittest, struct
from pathlib import Path
from unittest.mock import patch
from engine import icons
class IconTests(unittest.TestCase):
    def fixture(self):return b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",40,40)
    def test_valid_paths_and_payloads(self):
        data=self.fixture();self.assertTrue(icons.valid_png(data));self.assertFalse(icons.valid_png(b"html"))
        self.assertIsNone(icons.icon_key("item",-1));self.assertIsNone(icons.icon_key("job","../bad"))
        response=json.dumps({"fields":{"Icon":{"path":"ui/icon/020000/020001.tex"}}}).encode()
        with patch.object(icons,"download",side_effect=[response,data]) as request:
            self.assertEqual(icons.fetch_icon(("item","2")),data)
            self.assertIn("Item/2",request.call_args_list[0].args[0]);self.assertIn("asset?",request.call_args_list[1].args[0])
        with patch.object(icons,"download",return_value=data) as request:
            self.assertEqual(icons.fetch_icon(("job","PLD")),data);self.assertTrue(request.call_args.args[0].endswith("paladin.png"))
    def test_reject_arbitrary_asset_path(self):
        with patch.object(icons,"download",return_value=b'{"fields":{"Icon":{"path":"https://invalid.example/"}}}') as request:
            with self.assertRaises(ValueError):icons.fetch_icon(("item","2"))
            self.assertEqual(request.call_count,1)
    def test_cache_and_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache=icons.IconCache(True,Path(tmp));key=("item","2");data=self.fixture();cache.results.put((key,data));self.assertTrue(cache.poll());self.assertEqual(cache.get("item",2),data)
            self.assertEqual(len(cache.files()),1);self.assertEqual(icons.IconCache(True,Path(tmp)).get("item",2),data)
            self.assertIsNone(icons.IconCache(False,Path(tmp)).get("item",2))
