"""Synthetic release assets; no network, executable launch, or real installation."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import hashlib
import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import update_release as update


class UpdateTests(unittest.TestCase):
    def fixture(self,extra=()):
        name="Luciole-1.10.0-Windows-x64"
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w",zipfile.ZIP_DEFLATED) as z:
            for file,content in (("Luciole.exe",b"MZ launcher"),("App/VERSION",b"1.10.0\n"),
                    ("App/Luciole.pyw",b"# fixture"),("App/Luciole.cmd",b"rem fixture"),
                    ("App/Setup.cmd",b"rem fixture"),("App/collector/bin/Deucalion.exe",b"MZ collector")):
                z.writestr(name+"/"+file,content)
            for path,content in extra:z.writestr(path,content)
        binary=data.getvalue()
        checksum=(hashlib.sha256(binary).hexdigest()+"  "+name+".zip\n").encode()
        def asset(filename,data):
            return {"name":filename,"state":"uploaded","size":len(data),
                    "digest":"sha256:"+hashlib.sha256(data).hexdigest(),
                    "browser_download_url":update.BASE+"v1.10.0/"+filename}
        zip_asset=asset(name+".zip",binary)
        sha_asset=asset(name+".zip.sha256",checksum)
        release={"tag_name":"v1.10.0","draft":False,"prerelease":False,"assets":[zip_asset,sha_asset]}
        responses={update.API:json.dumps(release).encode(),zip_asset["browser_download_url"]:binary,
                   sha_asset["browser_download_url"]:checksum}
        return name,release,responses

    def test_numeric_version_and_stable_only(self):
        _,data,_=self.fixture()
        self.assertEqual(update.release_info(data,"1.9.9")[0],"1.10.0")
        self.assertIsNone(update.release_info(data,"1.10.0"))
        self.assertIsNone(update.release_info(data,"2.0.0"))
        self.assertIsNone(update.release_info(dict(data,prerelease=True),"1.0.0"))
        self.assertIsNone(update.release_info(dict(data,draft=True),"1.0.0"))
        with self.assertRaises(ValueError):update.release_info(dict(data,assets=[]),"1.0.0")
        data["assets"][0]["browser_download_url"]="https://example.com/evil.zip"
        with self.assertRaises(ValueError):update.release_info(data,"1.0.0")

    def test_verified_download_cache_select_and_tamper(self):
        name,data,responses=self.fixture()
        calls=[]
        def get(url,limit):
            calls.append(url);return responses[url]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cache=root/"updates";app=root/"original";app.mkdir()
            v,n,path,sha=update.download_latest("1.4.1",cache,get)
            self.assertEqual((v,n),("1.10.0",name))
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),sha)
            exe=update.stage_release(path,v,n,cache,sha)
            self.assertTrue(exe.is_file())
            self.assertEqual((exe.parent/"App/VERSION").read_text().strip(),v)
            update.remember_selected(cache,app,v,sha,exe)
            self.assertEqual(update.load_selected(cache,app,"1.4.1"),(v,exe))
            calls.clear()
            self.assertEqual(update.download_latest("1.4.1",cache,get)[2],path)
            self.assertEqual(len(calls),2) # cached ZIP, API and checksum only
            exe.write_bytes(b"MZ tampered")
            self.assertIsNone(update.load_selected(cache,app,"1.4.1"))

    def test_digest_rejection_and_archive_traversal(self):
        name,data,responses=self.fixture()
        url=data["assets"][0]["browser_download_url"]
        responses[url]+=b"bad"
        with tempfile.TemporaryDirectory() as tmp:
            cache=Path(tmp)
            with self.assertRaises(ValueError):
                update.download_latest("1.0.0",cache,lambda u,l:responses[u])
            self.assertFalse((cache/(name+".zip")).exists())
        for unsafe in ("../escape.py",name+"/App/../../escape",name+"/App/AUX.py",name+"/App/luciole.pyw"):
            _,_,responses=self.fixture([(unsafe,b"bad")])
            with tempfile.TemporaryDirectory() as tmp:
                cache=Path(tmp)
                with self.assertRaises(ValueError):
                    update.download_latest("1.0.0",cache,lambda u,l:responses[u])
                self.assertFalse((cache/(name+".zip")).exists())

    def test_stream_progress_reports_real_bytes(self):
        class Response(io.BytesIO):
            def geturl(self): return update.BASE+"v1.10.0/test.zip"
        body=b"x"*150000
        calls=[]
        with patch.object(update.urllib.request,"build_opener") as opener:
            opener.return_value.open.return_value=Response(body)
            self.assertEqual(update.fetch(update.BASE+"v1.10.0/test.zip",200000,lambda n,t:calls.append((n,t)),len(body)),body)
        self.assertEqual(calls[0],(0,len(body)))
        self.assertEqual(calls[-1],(len(body),len(body)))
        self.assertGreater(len(calls),3)
        self.assertEqual([n for n,_ in calls],sorted(n for n,_ in calls))

    def test_launcher_protocol_requires_consent_and_handles_offline(self):
        name,data,responses=self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"App";root.mkdir()
            (root/"VERSION").write_text("1.0.0")
            (root.parent/"Luciole.exe").touch()
            original_download=update.download_latest
            def mock_real(current,cache,*,status,progress):
                return original_download(current,cache,lambda u,l:responses[u],status=status,progress=progress)
            for answer,expected in (("no",0),("",0),("yes",10)):
                out=io.StringIO()
                with patch.object(update,"ROOT",root), patch.dict(update.os.environ,LOCALAPPDATA=tmp), patch.object(update.sys,"argv",["update_release.py","--launcher"]), patch.object(update.sys,"stdin",io.StringIO(answer)), patch.object(update,"download_latest",side_effect=lambda current,cache,**kw: mock_real(current,cache,**kw)), patch.object(update,"reuse_setup"), patch.object(update,"load_selected",return_value=None), patch.object(update,"launch",return_value=10) as launch,redirect_stdout(out):
                    self.assertEqual(update.main(),expected)
                    self.assertEqual(launch.called,answer=="yes")
                self.assertIn("PROMPT|1.10.0",out.getvalue())
                self.assertIn("STATUS|stage" if answer=="yes" else "STATUS|later",out.getvalue())
            out=io.StringIO()
            with patch.object(update,"ROOT",root),patch.dict(update.os.environ,LOCALAPPDATA=tmp),patch.object(update.sys,"argv",["update_release.py","--launcher"]),patch.object(update,"download_latest",side_effect=OSError("offline")),patch.object(update,"load_selected",return_value=None),redirect_stdout(out),redirect_stderr(io.StringIO()):
                self.assertEqual(update.main(),0)
            self.assertIn("STATUS|offline",out.getvalue())

    def test_url_allowlist(self):
        self.assertTrue(update.allowed_url("https://release-assets.githubusercontent.com/download"))
        self.assertFalse(update.allowed_url("http://github.com/julienlegac/Luciole"))
        self.assertFalse(update.allowed_url("https://github.com.evil.example/download"))
        self.assertFalse(update.allowed_url("https://user@github.com/download"))
        self.assertFalse(update.allowed_url("https://github.com:8080/download"))

if __name__=="__main__":
    unittest.main()
