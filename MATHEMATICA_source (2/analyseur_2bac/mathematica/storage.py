"""Préférences, fonctions enregistrées et historique (JSON dans %APPDATA%\\MATHEMATICA, conservés lors des mises à jour)."""
from __future__ import annotations
import json
import os
import tempfile
import time
from dataclasses import asdict

from analyseur.analyzer import Params

DEFAULTS = dict(language="fr", theme="dark", xmin=-6.0, xmax=6.0, ortho=False, show_asym=True, show_tangent=True,
                show_inflexion=True, save_dir=os.path.join(os.path.expanduser("~"), "Documents"))
MAX_HISTORY = 100


def data_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    d = os.path.join(base, "MATHEMATICA")
    os.makedirs(d, exist_ok=True)
    return d


def params_to_dict(p: Params) -> dict:
    d = asdict(p)
    d["studies"] = sorted(p.studies) if p.studies else None
    return d


def params_from_dict(d: dict) -> Params:
    d = dict(d)
    st = d.pop("studies", None)
    pcs = d.pop("pieces", None)
    ok = {k: v for k, v in d.items() if k in Params.__dataclass_fields__}
    return Params(pieces=[tuple(x) for x in pcs] if pcs else None, studies=set(st) if st else None, **ok)


def label_of(p: Params) -> str:
    if p.pieces:
        return "par morceaux : " + " | ".join(f"{e} si {c or 'sinon'}" for e, c in p.pieces)
    return p.expr


class Store:
    def __init__(self, folder: str | None = None):
        self.folder = folder or data_dir()
        os.makedirs(self.folder, exist_ok=True)
        self.settings = {**DEFAULTS, **self._read("settings.json", {})}
        self.saved = self._read("saved.json", [])
        self.history = self._read("history.json", [])

    # -- fichiers
    def _path(self, name):
        return os.path.join(self.folder, name)

    def _read(self, name, default):
        try:
            with open(self._path(name), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    def _write(self, name, obj):
        fd, tmp = tempfile.mkstemp(dir=self.folder, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self._path(name))        # écriture atomique : jamais de fichier à moitié écrit

    # -- préférences
    def set(self, key, value):
        self.settings[key] = value
        self._write("settings.json", self.settings)

    # -- fonctions enregistrées
    def save_function(self, name: str, p: Params):
        self.saved = [s for s in self.saved if s["name"] != name]
        self.saved.insert(0, dict(name=name, params=params_to_dict(p), created=time.strftime("%Y-%m-%d %H:%M")))
        self._write("saved.json", self.saved)

    def delete_saved(self, name: str):
        self.saved = [s for s in self.saved if s["name"] != name]
        self._write("saved.json", self.saved)

    # -- historique
    def add_history(self, p: Params):
        lab = label_of(p)
        self.history = [h for h in self.history if h["label"] != lab]
        self.history.insert(0, dict(label=lab, params=params_to_dict(p), time=time.strftime("%Y-%m-%d %H:%M")))
        del self.history[MAX_HISTORY:]
        self._write("history.json", self.history)

    def clear_history(self):
        self.history = []
        self._write("history.json", self.history)
