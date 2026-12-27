#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline successor regressions. Only disposable stores receive synthetic commits."""
import argparse
import copy
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch

import novacoreutils as nc
from successor_lock import candidate, extend as owner_extend

p = nc.projection


def chain(owner, lock):
    grows = {"growth": True} if getattr(owner, "GROWS", False) else {}
    return p.replacements(lock, owner.REVIEWED, **grows)


def pin_blob(repo, pin, name):
    return nc.git(repo, "cat-file", "blob", pin["files"][name]["blob"])


class Chain(unittest.TestCase):
    def exercise(self, owner, source):
        pin = owner.pin()
        prior, edges = chain(owner, pin)
        # The last delivery may only touch files added since the base.
        name = next(n for edge in reversed(edges) for n in edge[1] if n in prior["files"])
        self.assertNotEqual(prior["commit"], pin["commit"])
        with tempfile.TemporaryDirectory(dir=args.scratch) as work:
            root = Path(work)
            repo = root / "store"
            # No shared objects. Never change the supplied repositories.
            sp.check_call(["git", "clone", "--quiet", "--bare", "--no-hardlinks", "--no-tags",
                           "--template=", source, repo])
            env = dict(nc.ENV, GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                       GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")

            def git(*cmd, data=None):
                return sp.check_output(["git", "-C", repo, *cmd], input=data, env=env).decode().strip()

            def make(tree, *parents):
                return git("commit-tree", tree, *(arg for oid in parents for arg in ("-p", oid)),
                           "-m", "synthetic")

            def read(lock):
                owner.LOCK.write_bytes(p.canonical(lock))
                return owner.pin()

            def install(lock):
                with tempfile.TemporaryDirectory(dir=root) as out:
                    lock = read(lock)
                    for path, row in lock["notices"].items():
                        dest = Path(out) / path
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(nc.git(repo, "cat-file", "blob", row["blob"]))
                        dest.chmod(int(row["mode"], 8))
                    owner.export(repo, Path(out), lock, nc.git)
                    p.match(name, lock["files"][name], (Path(out) / name).read_bytes())

            with patch.object(owner, "LOCK", root / "lock"):
                install(prior)
                install(pin)
                # Change the same path again, retaining both earlier versions.
                git("read-tree", pin["commit"])
                blob = git("hash-object", "-w", "--stdin", data=b"// isolated fixture\n")
                git("update-index", "--cacheinfo", pin["files"][name]["mode"], blob, name)
                tree = git("write-tree")
                child = make(tree, pin["commit"])
                for names in ([], [name, name], ["README.md"], [next(iter(pin["notices"]))]):
                    with self.assertRaises(ValueError):
                        candidate(owner, repo, pin["commit"], child, names)
                extended = json.loads(candidate(owner, repo, pin["commit"], child, [name]))
                install(extended)
                _, edges = chain(owner, extended)
                self.assertEqual(edges[-1][1][name], pin["files"][name])

                for field, value in (("format", "unknown"), ("steps", []), ("hidden", True),
                                     ("anchor", {}), ("manifest_sha256", "0"*64)):
                    with self.subTest(field=field), self.assertRaises(ValueError):
                        read(dict(pin, **{field: value}))
                owner.LOCK.write_bytes(b'{"steps":[],' + p.canonical(pin)[1:])
                with self.assertRaisesRegex(ValueError, "duplicate key"):
                    owner.pin()
                broken = copy.deepcopy(extended)
                broken["steps"][-1]["previous"][name]["bytes"] = True
                with self.assertRaises(ValueError):
                    read(broken)
                broken = copy.deepcopy(extended)
                broken["steps"][-1]["previous"][name]["sha256"] = "0"*64
                with self.assertRaisesRegex(ValueError, "content"):
                    install(broken)
                broken = copy.deepcopy(pin)
                broken["steps"][0]["previous"].popitem()
                with self.assertRaises(ValueError):
                    read(broken)
                for key, bad in (("mode", "120000"), ("role", "notice"), ("bytes", False),
                                 ("blob", "0"*40), ("sha256", "0"*64)):
                    broken = copy.deepcopy(pin)
                    broken["files"][name][key] = bad
                    with self.subTest(key=key), self.assertRaises(ValueError):
                        install(broken)
                for parents in ((), (prior["commit"],), (pin["commit"], prior["commit"])):
                    with self.assertRaisesRegex(ValueError, "direct child"):
                        install(dict(extended, commit=make(tree, *parents)))
                git("update-index", "--cacheinfo", "100644", blob, "README.md")
                outside = git("write-tree")
                with self.assertRaisesRegex(ValueError, "undeclared"):
                    install(dict(extended, tree=outside, commit=make(outside, pin["commit"])))
                marker = repo / "objects/info/alternates"
                marker.parent.mkdir(exist_ok=True)
                marker.touch()
                with self.assertRaisesRegex(ValueError, "external or incomplete"):
                    install(extended)
                marker.unlink()
                loose = repo / "objects" / blob[:2] / blob[2:]
                self.assertTrue(loose.is_file())
                loose.unlink()
                with self.assertRaises(sp.CalledProcessError):
                    install(extended)

    def growth(self, owner, source, neuf, touched, alias):
        """Added and outside paths: declared ones install, anything else is refused."""
        pin, dehors = owner.pin(), "tools/fixture.py"
        with tempfile.TemporaryDirectory(dir=args.scratch) as work:
            root = Path(work)
            repo = root / "store"
            sp.check_call(["git", "clone", "--quiet", "--bare", "--no-hardlinks", "--no-tags",
                           "--template=", source, repo])
            env = dict(nc.ENV, GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                       GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")

            def git(*cmd, data=None):
                return sp.check_output(["git", "-C", repo, *cmd], input=data, env=env).decode().strip()

            def commit(*edits, parent=pin["commit"]):
                git("read-tree", parent)
                for name, data, mode in edits:
                    if data is None:
                        git("update-index", "--index-info", data=f"0 {'0' * 40}\t{name}\n".encode())
                    else:
                        git("update-index", "--add", "--cacheinfo", mode,
                            git("hash-object", "-w", "--stdin", data=data), name)
                return git("commit-tree", git("write-tree"), "-p", parent, "-m", "synthetic")

            ajout, change = (neuf, b"// neuf\n", "100644"), (touched, b"// change\n", "100644")
            outil = (dehors, b"# outil\n", "100644")
            child = commit(ajout, change, outil)
            grown = json.loads(owner_extend(owner, repo, child))
            self.assertEqual(grown["format"], p.GROWTH)
            self.assertEqual(len(grown["files"]), len(pin["files"]) + 1)
            step = grown["steps"][-1]
            self.assertEqual((step["previous"][neuf], step["outside"]), (None, [dehors]))
            with patch.object(owner, "LOCK", root / "lock"):
                def install(lock):
                    owner.LOCK.write_bytes(p.canonical(lock))
                    lock = owner.pin()
                    with tempfile.TemporaryDirectory(dir=root) as out:
                        p.install_chain(repo, Path(out), *owner.lineage(lock), nc.git, owner.owned, owner.DIRECTORIES)
                        return (Path(out) / neuf).read_bytes(), (Path(out) / dehors).exists()

                self.assertEqual(install(grown), (b"// neuf\n", False))

                def refuse(message, edit):
                    broken = copy.deepcopy(grown)
                    edit(broken, broken["steps"][-1])
                    with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                        install(broken)

                refuse("replacement step", lambda l, s: l.update(format=p.CHAIN))
                refuse("reviewed predecessor", lambda l, s: s["previous"].pop(neuf))
                refuse("addition or removal", lambda l, s: s.pop("outside"))
                refuse("outside paths", lambda l, s: s.update(outside=[]))
                refuse("outside paths", lambda l, s: s.update(outside=[dehors, dehors]))
                refuse("replacement step", lambda l, s: s.update(hidden=True))
                refuse("expected named", lambda l, s: l["files"].pop(neuf))
                refuse("undeclared", lambda l, s: s.update(outside=[dehors, "tools/zero.py"]))
                refuse("expected named", lambda l, s: s["previous"].update({touched: None}))

                def hidden(l, s):
                    del s["previous"][neuf], l["files"][neuf]
                    s["outside"] = [neuf, dehors]
                refuse("owned path declared outside", hidden)
            for edits, message in (((change, (neuf, b"x", "120000")), Path(neuf).name),
                                   (((touched, None, ""),), "addition or removal"),
                                   (((touched, pin_blob(repo, pin, touched), "100755"),), "mode or predecessor"),
                                   ((("migration/inventory.json", b"{}", "100644"),), "migration evidence"),
                                   (((next(iter(pin["notices"])), b"x", "100644"),), "notice"),
                                   (((alias, b"x", "100644"),), "case alias")):
                with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                    candidate_lock = json.loads(owner_extend(owner, repo, commit(*edits)))
                    with patch.object(owner, "LOCK", root / "lock"):
                        owner.LOCK.write_bytes(p.canonical(candidate_lock))
                        owner.pin()

    def test_kernel_growth(self):
        self.growth(nc.kernel, args.kernel, "novaOS/kernel/src/fixture/neuf.rs",
                    "novaOS/kernel/src/main.rs", "novaOS/kernel/src/MAIN.rs")

    def test_drivers_growth(self):
        self.growth(nc.drivers, args.drivers, "novaOS/libs/fixture/neuf.rs",
                    "novaOS/user/ethernet-pci/acteur.rs", "novaOS/user/ethernet-pci/ACTEUR.RS")

    def test_shell_growth(self):
        if args.shell is None:
            self.skipTest("supply --shell to test NovaShell")
        self.growth(nc.shell, args.shell, "components/shell/neuf.rs",
                    "components/shell/main.rs", "components/shell/MAIN.rs")

    def test_auth_growth(self):
        if args.auth is None:
            self.skipTest("supply --auth to test NovaAuth")
        self.growth(nc.auth, args.auth, "novaOS/user/novaauth/comptes/neuf.rs",
                    "novaOS/user/novaauth/src/paquet_elf.rs", "novaOS/user/novaauth/src/PAQUET_elf.rs")

    def test_kernel(self):
        self.exercise(nc.kernel, args.kernel)

    def test_net(self):
        if args.net is None:
            self.skipTest("supply --net to test NovaNet")
        self.exercise(nc.net, args.net)

    def test_shell(self):
        if args.shell is None:
            self.skipTest("supply --shell to test NovaShell")
        # Le reçu lie aussi des fichiers de NovaOS : test_novacoreutils.py le contrôle.
        with patch.object(nc.shell, "checked_receipt"):
            self.exercise(nc.shell, args.shell)

    def test_auth(self):
        if args.auth is None:
            self.skipTest("supply --auth to test NovaAuth")
        self.exercise(nc.auth, args.auth)
        pin = nc.auth.pin()
        # The reviewed boundary cannot be altered through the anchor.
        for key in ("reserved", "system", "boundary_sha256"):
            broken = copy.deepcopy(pin)
            broken["anchor"]["metadata"].pop(key)
            with self.subTest(key=key), self.assertRaises(ValueError):
                chain(nc.auth, broken)

    def test_drivers(self):
        self.exercise(nc.drivers, args.drivers)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("kernel", "drivers", "scratch"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--net", type=Path)
    cli.add_argument("--auth", type=Path)
    cli.add_argument("--shell", type=Path)
    args = cli.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
