import io
import hashlib
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import launch as app

class Reply(io.BytesIO):
    def __init__(self, body, status, cr=""):
        super().__init__(body)
        self.status=status
        self.headers={"Content-Range":cr}

class Portable(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"test.gguf"
        self.item=dict(size=6,sha256=hashlib.sha256(b"abcdef").hexdigest(),url="https://example.org/sample")
        self.part=self.path.with_suffix(".gguf.part")

    def test_resume(self):
        self.part.write_bytes(b"abc")
        def opener(req,timeout):
            self.assertEqual(req.get_header("Range"),"bytes=3-")
            return Reply(b"def",206,"bytes 3-5/6")
        app.fetch(self.item,self.path,opener)
        self.assertEqual(self.path.read_bytes(),b"abcdef")
        self.assertFalse(self.part.exists())

    def test_ignored_range(self):
        self.part.write_bytes(b"abc")
        app.fetch(self.item,self.path,lambda *a,**k: Reply(b"abcdef",200))
        self.assertEqual(self.path.read_bytes(),b"abcdef")

    def test_bad_range(self):
        self.part.write_bytes(b"abc")
        with self.assertRaises(ValueError):
            app.fetch(self.item,self.path,lambda *a,**k: Reply(b"cde",206,"bytes 2-4/6"))
        self.assertEqual(self.part.read_bytes(),b"abc")

    def test_wrong_hash(self):
        with self.assertRaises(ValueError):
            app.fetch(self.item,self.path,lambda *a,**k: Reply(b"defabc",200))
        self.assertFalse(self.path.exists())

    def test_manual_file(self):
        self.path.write_bytes(b"abcdef")
        app.fetch(self.item,self.path,None)
        self.path.write_bytes(b"broken")
        with self.assertRaises(ValueError):
            app.fetch(self.item,self.path,None)
        self.assertEqual(self.path.read_bytes(),b"broken")

    def test_presets(self):
        slots=set()
        for mode,cap in [("128k","131072"),("256k","262144")]:
            a,b=[app.profile(mode,preset=v) for v in ("v6","v9")]
            self.assertEqual(a["args"],b["args"])
            self.assertEqual(b["env"],{**a["env"],**dict.fromkeys(app.V9_ONLY,"1")})
            self.assertTrue(set(a["env"]).isdisjoint(app.V9_ONLY))
            for p in (a,b):
                slots.add(p["slot_save_path"])
                self.assertEqual(p["host"],"127.0.0.1")
                for k,v in {"--kv":"q4_0","--max-context":cap,"--spec":"3","--spec-min-p":"0.5",
                            "--vram-reserve-mib":"1536","--pool-workers":"10"}.items():
                    self.assertEqual(p["args"][p["args"].index(k)+1],v)
                self.assertEqual(p["env"]["STRATA_KI7"],"1016")
                self.assertEqual(p["env"]["STRATA_KI8"],"2128")
        self.assertEqual(len(slots),4)

    def test_original_requires_binary(self):
        with self.assertRaises(ValueError):
            app.profile("128k",runtime=self.path.parent,preset="v6",original=True)

    def test_manifest(self):
        self.assertEqual(sum(f["size"] for f in app.FILES),32939362848)
        for item in app.FILES:
            self.assertTrue(item["url"].endswith("/"+item["file"]))
            self.assertRegex(item["sha256"],"^[a-f0-9]{64}$")
            self.assertTrue(item["url"].startswith("https://huggingface.co/unsloth/"))

    def test_no_first_shard_after_preparation(self):
        with patch.object(app,"DATA",self.path.parent),patch.object(app,"PREP",self.path.parent),\
             patch.object(app,"ready",return_value=True),patch.object(app,"fetch") as fetch,\
             patch.object(app,"FILES",[self.item|{"file":f"{n}.gguf"} for n in range(3)]):
            fetch.side_effect=lambda _,p: p.write_bytes(b"abcdef") if p.parent.exists() else (p.parent.mkdir(),p.write_bytes(b"abcdef"))
            app.prepare()
            self.assertEqual([call.args[1].name for call in fetch.call_args_list],["1.gguf","2.gguf"])

if __name__=="__main__":
    unittest.main()

