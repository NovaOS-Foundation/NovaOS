#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Refus attendus d'une livraison NovaSDK, sur des clones jetables."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

import novacoreutils as nc
import novasdk_source as sdk

REPO = None
ENV = dict(nc.ENV, GIT_ALLOW_PROTOCOL="file", GIT_AUTHOR_NAME="essai", GIT_AUTHOR_EMAIL="essai@invalid",
           GIT_COMMITTER_NAME="essai", GIT_COMMITTER_EMAIL="essai@invalid")
REFUS = (ValueError, KeyError, sp.CalledProcessError)


class Livraison(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.clone = self.base / "sdk"
        sp.run(["git", "clone", "-q", "--no-local", "--no-tags", "--no-checkout", REPO, self.clone], check=True, env=ENV)
        self.lock = sdk.pin()
        self.git("checkout", "-q", "--detach", self.lock["commit"])

    def git(self, *args):
        return sp.run(["git", "-C", self.clone, *args], check=True, env=ENV, capture_output=True, text=True).stdout.strip()

    def livrer(self, manifeste=False):
        self.git("add", "-A")
        if manifeste:
            sp.run([sys.executable, "-B", "tools/manifest.py", "--write"], cwd=self.clone, check=True, env=ENV,
                   stdout=sp.DEVNULL)
            self.git("add", "-A")
        self.git("commit", "-q", "--no-verify", "-m", "essai")
        return self.git("rev-parse", "HEAD")

    def candidat(self, commit):
        return json.loads(sdk.refresh(self.clone, commit, nc.git))

    def test_ajout_declare_admis_et_rendu(self):
        (self.clone / "novaOS/libs/nova-system/src/neuf.rs").write_text("// neuf\n")
        lock = self.candidat(self.livrer(manifeste=True))
        self.assertEqual(len(lock["files"]), len(self.lock["files"]) + 1)
        out = self.base / "out"
        out.mkdir()
        sdk.export(self.clone, out, lock, nc.git)
        self.assertEqual((out / "novaOS/libs/nova-system/src/neuf.rs").read_text(), "// neuf\n")
        # L'ancien verrou ne couvre pas la nouvelle révision.
        with self.assertRaises(REFUS):
            sdk.export(self.clone, self.base / "autre", dict(self.lock, commit=lock["commit"], tree=lock["tree"]), nc.git)
        self.assertFalse((self.base / "autre").exists())

    def test_fichier_non_declare_refuse(self):
        (self.clone / "novaOS/abi/cache2.rs").write_text("// oubli\n")
        with self.assertRaisesRegex(ValueError, "delivery entries"):
            self.candidat(self.livrer())

    def test_contenu_change_sans_manifeste_refuse(self):
        with (self.clone / "novaOS/user/gate.rs").open("a") as f:
            f.write("\n")
        with self.assertRaisesRegex(ValueError, "delivery entries"):
            self.candidat(self.livrer())

    def test_chemin_historique_retire_refuse(self):
        (self.clone / "novaOS/user/gate.rs").unlink()
        with self.assertRaisesRegex(ValueError, "current manifest"):
            self.candidat(self.livrer(manifeste=True))

    def test_inventaire_historique_change_refuse(self):
        with (self.clone / "migration/inventory.json").open("a") as f:
            f.write("\n")
        with self.assertRaisesRegex(ValueError, "historical manifest"):
            self.candidat(self.livrer())

    def test_histoire_etrangere_refusee(self):
        self.git("checkout", "-q", "--orphan", "ailleurs")
        with self.assertRaises(sp.CalledProcessError):
            self.candidat(self.livrer())

    def test_verrou_altere_refuse(self):
        nom = "novaOS/user/gate.rs"
        for cle, valeur in (("commit", "0" * 40), ("tree", "0" * 40), ("source", "0" * 40), ("current_sha256", "0" * 64),
                            ("files", {n: r for n, r in self.lock["files"].items() if n != nom})):
            with self.subTest(cle), self.assertRaises(REFUS):
                sdk.export(self.clone, self.base / cle, dict(self.lock, **{cle: valeur}), nc.git)
            self.assertFalse((self.base / cle).exists())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: test_novasdk_delivery.py DEPOT_NOVASDK")
    REPO = str(Path(sys.argv.pop(1)).resolve(strict=True))
    unittest.main()
