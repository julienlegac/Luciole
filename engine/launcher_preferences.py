"""Small shared preferences file for launcher and app; keep other settings untouched."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import json
import os
import unicodedata
import tempfile

def preferences_path(settings):
    return Path(settings).with_name("Luciole.launcher.settings.json")

def valid_world(value):
    if not isinstance(value,str):return False
    return value=="" or (1<=len(value)<=41 and value[0].isalnum() and
        all(c.isalnum() or unicodedata.category(c).startswith("M") or c in " '-" for c in value))


def read_preferences(path,language,world,languages):
    try:
        cfg=json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(cfg,dict):return language,world
        candidate=cfg.get("language")
        if isinstance(candidate,str) and candidate in languages:language=candidate
        candidate=cfg.get("farm_world")
        if valid_world(candidate):world=candidate
    except (OSError,ValueError,TypeError):pass
    return language,world

def save_preferences(path,language,world,languages,*,change=None):
    if language not in languages or not valid_world(world):return
    path=Path(path)
    if change in ("language","farm_world"):
        old_lang,old_world=read_preferences(path,language,world,languages)
        if change=="language":world=old_world
        else:language=old_lang
    temp=None
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent,mode="w",encoding="utf-8",suffix=".tmp",delete=False) as out:
            temp=Path(out.name)
            json.dump({"language":language,"farm_world":world},out,ensure_ascii=False)
        os.replace(temp,path)
    except OSError:pass
    finally:
        if temp is not None:
            try:temp.unlink(missing_ok=True)
            except OSError:pass
