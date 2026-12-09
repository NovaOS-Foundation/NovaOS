# SPDX-License-Identifier: MIT
"""Offline regression for the Kernel replacement lock. Only disposable stores are mutated."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
import zlib
from unittest.mock import patch

import novacoreutils as nc

kernel = nc.kernel
NAME = "novaOS/kernel/src/hardware/physical_dma/port_oem.rs"


class Successor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=args.scratch)
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.repo = cls.root / "bare"
        cls.lock = cls.root / "lock"
        pin = kernel.pin()
        cls.base = kernel.predecessor(pin) or pin
        sp.check_call(["git", "init", "-q", "--bare", "--template=", cls.repo], env=nc.ENV)
        # Keep the replaced historical blob loose so pack lookup order cannot
        # hide its corruption in the negative test.
        old_oid = cls.base["files"][NAME]["blob"]
        objects = nc.git(args.kernel, "rev-list", "--objects", "--no-object-names", kernel.BASE).splitlines()
        objects.remove(old_oid.encode())
        pack = sp.check_output(["git", "-C", args.kernel, "pack-objects", "--stdout",
                                "--window=0", "--no-reuse-delta"],
                               input=b"\n".join(objects) + b"\n", env=nc.ENV)
        cls.git("index-pack", "--stdin", data=pack)
        original = nc.git(args.kernel, "cat-file", "blob", old_oid)
        nc.require(cls.git("hash-object", "-w", "--stdin", data=original) == old_oid, "fixture object")
        data = b"// synthetic fixture\n"
        old = cls.base["files"][NAME]
        row = dict(old, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                   blob=cls.git("hash-object", "-w", "--stdin", data=data))
        cls.good = dict(cls.base, format=kernel.FORMAT, previous={NAME: old},
                        base=dict(commit=kernel.BASE, tree=cls.base["tree"], lock_sha256=kernel.BASE_DIGEST),
                        files={**cls.base["files"], NAME: row})
        cls.good.update(cls.commit())
        patcher = patch.object(kernel, "LOCK", cls.lock)
        patcher.start()
        cls.addClassCleanup(patcher.stop)

    @classmethod
    def git(cls, *cmd, data=None):
        env = dict(nc.ENV, GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                   GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        return sp.check_output(["git", "-C", cls.repo, *cmd], env=env, input=data).decode().strip()

    @classmethod
    def commit(cls, extra=(), parent=kernel.BASE):
        cls.git("read-tree", kernel.BASE)
        cls.git("update-index", "--add", "--cacheinfo", "100644", cls.good["files"][NAME]["blob"], NAME)
        if extra == ("remove",):
            cls.git("update-index", "--index-info", data=b"0 " + b"0"*40 + b"\tREADME.md\n")
        elif extra:
            cls.git("update-index", *extra)
        tree = cls.git("write-tree")
        return dict(tree=tree, commit=cls.git("commit-tree", tree, "-p", parent, "-m", "fixture"))

    def read(self, lock):
        self.lock.write_text(json.dumps(lock))
        return kernel.pin()

    def install(self, lock):
        lock = self.read(lock)
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            root = Path(tmp)
            for name, row in lock["notices"].items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(nc.git(self.repo, "cat-file", "blob", row["blob"]))
                path.chmod(int(row["mode"], 8) & 0o777)
            kernel.export(self.repo, root, lock, nc.git)
            kernel.match(NAME, lock["files"][NAME], (root / NAME).read_bytes())
            return kernel.receipt(lock)

    def test_both_formats(self):
        old = self.install(self.base)
        new = self.install(self.good)
        self.assertNotIn("replacements", old)
        self.assertEqual(new["replacements"][NAME], dict(before=self.base["files"][NAME],
                                                         after=self.good["files"][NAME]))
        self.assertEqual(new["base"]["commit"], old["commit"])

    def test_schema(self):
        for changes in (dict(format="unknown"), dict(extra=True), dict(previous={}),
                        dict(previous={"other": {}}), dict(base={}), dict(manifest_sha256="0"*64),
                        dict(files=self.base["files"])):
            with self.subTest(fields=list(changes)), self.assertRaises(ValueError):
                self.read(dict(self.good, **changes))
        self.lock.write_text('{"format":"other",' + json.dumps(self.good)[1:])
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            kernel.pin()

    def test_bad_rows(self):
        for key, value, reason in (("role", "notice", NAME), ("bytes", True, NAME),
                                   ("mode", "100755", "content-only"), ("blob", "0"*40, "mode or blob"),
                                   ("bytes", 0, "content"), ("sha256", "0"*64, "content")):
            lock = copy.deepcopy(self.good)
            lock["files"][NAME][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, reason):
                self.install(lock)
        lock = copy.deepcopy(self.good)
        lock["previous"][NAME]["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "historical lock"):
            self.read(lock)

    def test_lineage_and_entire_tree(self):
        blob = self.good["files"][NAME]["blob"]
        cases = [
            (dict(tree="0"*40), "wrong commit or tree"),
            (self.commit(parent=self.base["projection"]), "direct child"),
            (self.commit(("--cacheinfo", "100644", blob, "README.md")), "undeclared"),
            (self.commit(("--add", "--cacheinfo", "100644", blob, "extra")), "addition"),
            (self.commit(("remove",)), "removal"),
            (self.commit(("--cacheinfo", "120000", blob, NAME)), NAME),
            (self.commit(("--cacheinfo", "100755", blob, NAME)), "mode or blob"),
        ]
        for delta, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.install(dict(self.good, **delta))

    def test_corrupt_previous_blob_even_when_replaced(self):
        oid = self.base["files"][NAME]["blob"]
        path = self.repo / "objects" / oid[:2] / oid[2:]
        saved = self.root / "previous"
        path.rename(saved)
        try:
            path.write_bytes(zlib.compress(b"blob 3\0bad"))
            with self.assertRaises((ValueError, sp.CalledProcessError)):
                self.install(self.good)
        finally:
            saved.replace(path)

    def test_alternates_and_missing_blob(self):
        alternate = self.repo / "objects/info/alternates"
        alternate.parent.mkdir(exist_ok=True)
        alternate.write_bytes(b"")
        try:
            with self.assertRaisesRegex(ValueError, "external or incomplete"):
                self.install(self.good)
        finally:
            alternate.unlink()
        oid = self.good["files"][NAME]["blob"]
        path = self.repo / "objects" / oid[:2] / oid[2:]
        saved = path.read_bytes()
        path.unlink()
        try:
            with self.assertRaises(sp.CalledProcessError):
                self.install(self.good)
        finally:
            path.write_bytes(saved)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
