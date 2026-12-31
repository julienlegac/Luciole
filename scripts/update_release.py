"""Download verified stable Windows releases from Luciole's own GitHub repository.

The downloaded archive is never run silently. It is staged next to the retained
versions in LocalAppData, and the user may start it or keep the current version.
No elevation, source archives, game data, history, or existing install replacement.
"""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com/repos/julienlegac/Luciole/releases/latest"
BASE = "https://github.com/julienlegac/Luciole/releases/download/"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com", "github-releases.githubusercontent.com"}
MAX_ZIP = 64 * 1024 * 1024
MAX_UNPACKED = 160 * 1024 * 1024
SEMVER = re.compile(r"v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")


def version(value):
    match = SEMVER.fullmatch(value)
    if not match:
        raise ValueError("Invalid stable version")
    return tuple(int(i) for i in match.groups())


def allowed_url(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https" and p.hostname in HOSTS and p.port in (None, 443) and not p.username and not p.password


class GithubRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise ValueError("Unexpected update redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit, progress=None, expected_size=None):
    if not allowed_url(url):
        raise ValueError("Unexpected update URL")
    request = urllib.request.Request(url, headers={"User-Agent": "Luciole-updater",
                                                   "Accept": "application/vnd.github+json"})
    with urllib.request.build_opener(GithubRedirect()).open(request, timeout=8) as response:
        if not allowed_url(response.geturl()):
            raise ValueError("Unexpected download destination")
        if progress is None:
            data = response.read(limit + 1)
        else:
            chunks = []
            done = 0
            total = expected_size if expected_size is not None else -1
            progress(0, total)
            while True:
                chunk = response.read(min(65536, limit + 1 - done))
                if not chunk:
                    break
                chunks.append(chunk)
                done += len(chunk)
                if done > limit or (total >= 0 and done > total):
                    raise ValueError("Update exceeds expected size")
                progress(done, total)
            data = b"".join(chunks)
    if len(data) > limit:
        raise ValueError("Update exceeds size limit")
    return data


def release_info(data, current):
    if data["draft"] or data["prerelease"]:
        return None
    tag = data["tag_name"]
    latest = version(tag)
    if latest <= version(current):
        return None
    v = ".".join(map(str, latest))
    if tag != "v" + v:
        raise ValueError("Unexpected release tag")
    name = f"Luciole-{v}-Windows-x64"
    required = [name + ".zip", name + ".zip.sha256"]
    assets = data["assets"]
    selected = []
    for filename in required:
        matches = [a for a in assets if a["name"] == filename]
        if len(matches) != 1:
            raise ValueError("Windows update/checksum asset missing or duplicated")
        asset = matches[0]
        if (asset["state"] != "uploaded" or
                asset["browser_download_url"] != BASE + tag + "/" + filename or
                not 0 < int(asset["size"]) <= (MAX_ZIP if filename.endswith(".zip") else 4096)):
            raise ValueError("Invalid update asset")
        digest = asset.get("digest", "")
        if not digest.startswith("sha256:") or not HEX.fullmatch(digest[7:]):
            raise ValueError("GitHub SHA-256 metadata missing")
        selected.append(asset)
    return v, name, selected[0], selected[1]


def verify_blob(data, asset):
    if len(data) != asset["size"] or "sha256:" + hashlib.sha256(data).hexdigest() != asset["digest"]:
        raise ValueError("Update asset checksum/size mismatch")


def checksum_text(data, filename):
    m = re.fullmatch(r"([0-9a-f]{64})[ \t]+\*?" + re.escape(filename) + r"\r?\n?", data.decode("ascii"))
    if not m:
        raise ValueError("Invalid release checksum file")
    return m.group(1)


def validated_archive(path, v, name):
    """Validate all archive paths before writing any file."""
    reserved = {"CON", "PRN", "AUX", "NUL"} | {f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10)}
    paths = {}
    total = 0
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            raw = info.filename
            parts = raw.split("/")
            if (len(parts) < 2 or parts[0] != name or info.is_dir()
                or any(not part or part in (".", "..") or part.endswith((".", " "))
                       or part.split(".")[0].upper() in reserved
                       or any(c in part for c in '\\\\:*?"<>|') or any(ord(c)<32 for c in part)
                       for part in parts)
                or stat.S_ISLNK(info.external_attr >> 16)
                or info.flag_bits & 1):
                raise ValueError("Unsafe update archive path")
            if not (parts == [name, "Luciole.exe"] or len(parts) >= 3 and parts[1] == "App"):
                raise ValueError("Unexpected archive layout")
            folded = raw.casefold()
            if folded in paths:
                raise ValueError("Duplicate archive path")
            paths[folded] = info
            total += info.file_size
            if total > MAX_UNPACKED or len(paths)>12000:
                raise ValueError("Update archive too large")
        for key in paths:
            segments = key.split("/")
            if any("/".join(segments[:i]) in paths for i in range(1,len(segments))):
                raise ValueError("Conflicting update paths")
        required = ("Luciole.exe", "App/VERSION", "App/Luciole.pyw", "App/Luciole.cmd",
                    "App/Setup.cmd", "App/collector/bin/Deucalion.exe")
        if any((name+"/"+x).casefold() not in paths for x in required):
            raise ValueError("Incomplete Windows update")
        if archive.read(name+"/App/VERSION").decode("ascii").strip() != v:
            raise ValueError("Update version mismatch")
        for exe in ("Luciole.exe", "App/collector/bin/Deucalion.exe"):
            with archive.open(name+"/"+exe) as f:
                if f.read(2)!=b"MZ":
                    raise ValueError("Invalid Windows executable")
        if archive.testzip() is not None:
            raise ValueError("Invalid update archive CRC")
    return True


def download_latest(current, cache, get=fetch, *, status=None, progress=None):
    status = status or (lambda state: None)
    status("checking")
    info = release_info(json.loads(get(API, 512000)), current)
    if info is None:
        return None
    v, name, zip_asset, checksum_asset = info
    checksum = get(checksum_asset["browser_download_url"], 4096)
    verify_blob(checksum, checksum_asset)
    sha = checksum_text(checksum, name+".zip")
    if "sha256:"+sha != zip_asset["digest"]:
        raise ValueError("Release checksums disagree")
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / (name+".zip")
    if path.is_file() and path.stat().st_size == zip_asset["size"]:
        try:
            verify_blob(path.read_bytes(), zip_asset)
            if progress: progress(zip_asset["size"], zip_asset["size"])
            status("verify")
            validated_archive(path,v,name)
            return v,name,path,sha
        except (ValueError,OSError,zipfile.BadZipFile):
            pass
    status("download")
    if get is fetch and progress is not None:
        data = get(zip_asset["browser_download_url"], MAX_ZIP, progress, zip_asset["size"])
    else:
        data = get(zip_asset["browser_download_url"], MAX_ZIP)
        if progress: progress(len(data), zip_asset["size"])
    status("verify")
    verify_blob(data, zip_asset)
    # A unique temporary file avoids interfering with another download.
    with tempfile.NamedTemporaryFile(dir=cache,suffix=".partial.zip",delete=False) as handle:
        temp = Path(handle.name)
        handle.write(data)
    try:
        validated_archive(temp,v,name)
        os.replace(temp,path)
    finally:
        if temp.exists():
            temp.unlink()
    return v,name,path,sha


def stage_release(path, v, name, cache, sha):
    if path.stat().st_size>MAX_ZIP or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError('Update checksum changed before extraction')
    validated_archive(path,v,name)
    # Never overwrite an existing version or any user settings. Each accepted
    # installation gets a fresh directory, even if a previous one exists.
    stage = Path(tempfile.mkdtemp(prefix=name+"-",dir=cache))
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            rel = PurePosixPath(info.filename)
            out = stage.joinpath(*rel.parts)
            out.parent.mkdir(parents=True,exist_ok=True)
            with archive.open(info) as src, out.open("xb") as dst:
                shutil.copyfileobj(src,dst)
    return stage/name/"Luciole.exe"


def reuse_setup(destination):
    """Reuse only known public catalogs and pinned DLL if setup code matches."""
    import setup_release as setup
    for filename in ("scripts/setup_release.py","scripts/build_catalogs.py"):
        if (ROOT/filename).read_bytes() != (destination/filename).read_bytes():
            return
    if setup.valid_catalogs():
        for name in setup.CATALOGS:
            file=name+".json.gz"
            shutil.copyfile(ROOT/"engine"/file,destination/"engine"/file)
    if setup.valid_dll():
        shutil.copyfile(setup.DLL,destination/"collector/bin"/setup.DLL.name)


def pointer_path(cache, root):
    key=hashlib.sha256(str(root.resolve()).casefold().encode("utf-8")).hexdigest()[:24]
    return cache/("selected-"+key+".json")


def load_selected(cache, root, current):
    """Only reuse a version previously accepted by this launcher, and verify
    its packaged files against the originally verified archive before starting."""
    try:
        data=json.loads(pointer_path(cache,root).read_text(encoding="utf-8"))
        v=data["version"]
        if version(v)<=version(current):return None
        name="Luciole-"+v+"-Windows-x64"
        folder=data["folder"]
        if not re.fullmatch(re.escape(name)+r"-[a-zA-Z0-9_]+",folder):return None
        path=cache/(name+".zip")
        if not path.is_file() or path.stat().st_size>MAX_ZIP:return None
        if hashlib.sha256(path.read_bytes()).hexdigest()!=data["sha256"]:return None
        validated_archive(path,v,name)
        stage=cache/folder
        # Reject redirected stages and modified files; do not overwrite them.
        if stage.resolve().parent!=cache.resolve() or stage.is_symlink():return None
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                f=stage.joinpath(*PurePosixPath(info.filename).parts)
                if not f.is_file() or not f.resolve().is_relative_to(stage.resolve()) or f.stat().st_size!=info.file_size:
                    return None
                if hashlib.sha256(f.read_bytes()).digest()!=hashlib.sha256(archive.read(info)).digest():
                    return None
        return v,stage/name/"Luciole.exe"
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile):
        return None


def remember_selected(cache,root,v,sha,exe):
    folder=exe.parent.parent.name
    data={"version":v,"folder":folder,"sha256":sha}
    with tempfile.NamedTemporaryFile(dir=cache,suffix=".tmp",delete=False,mode="w",encoding="utf-8") as handle:
        temp=Path(handle.name)
        json.dump(data,handle)
    try:os.replace(temp,pointer_path(cache,root))
    finally:
        if temp.exists():temp.unlink()


def launch(exe):
    subprocess.Popen([str(exe),"--skip-update"],cwd=exe.parent,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 10


def main():
    launcher_mode = "--launcher" in sys.argv
    def status(state):
        if launcher_mode: print("STATUS|" + state, flush=True)
    def progress(done, total):
        if launcher_mode: print(f"PROGRESS|{done}|{total}", flush=True)
    # A developer checkout must not be silently replaced by a public release.
    if (ROOT/".git").exists() or not (ROOT.parent/"Luciole.exe").is_file():
        return 0
    current = (ROOT/"VERSION").read_text(encoding="ascii").strip()
    cache = Path(os.environ["LOCALAPPDATA"])/"Luciole.updates"
    selected=load_selected(cache,ROOT,current)
    try:
        update=download_latest(selected[0] if selected else current,cache, status=status, progress=progress if launcher_mode else None)
        if update is not None:
            v,name,path,sha = update
            if launcher_mode:
                print("PROMPT|" + v, flush=True)
                accepted = sys.stdin.readline().strip() == "yes"
            else:
                import tkinter as tk
                from tkinter import messagebox
                window = tk.Tk()
                window.withdraw()
                window.attributes("-topmost",True)
                try:
                    accepted = messagebox.askyesno("Luciole "+v,
                        f"Luciole {v} has been downloaded and verified. Start the new version now?\n"
                        "Your history, favorites and settings remain unchanged. The previous version stays available.\n\n"
                        f"Luciole {v} a été téléchargée et vérifiée. Lancer la nouvelle version ?\n"
                        "Votre historique, favoris et réglages sont conservés. L'ancienne version reste disponible.",
                        parent=window)
                finally:
                    window.destroy()
            if accepted:
                status("stage")
                exe = stage_release(path,v,name,cache,sha)
                try:
                    reuse_setup(exe.parent/"App")
                except (OSError,ValueError,TypeError):
                    pass
                result=launch(exe)
                try:remember_selected(cache,ROOT,v,sha,exe)
                except OSError:pass # Already launched; do not launch the older app too.
                return result
            status("later")
        else:
            status("current")
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile,RuntimeError) as e:
        status("offline")
        print("Update unavailable; current version retained:",type(e).__name__,file=sys.stderr)
    if selected:
        status("selected")
        try:return launch(selected[1])
        except OSError:pass
    return 0


if __name__=="__main__":
    raise SystemExit(main())
