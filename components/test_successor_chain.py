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
from successor_lock import candidate

p = nc.projection


class Chain(unittest.TestCase):
    def exercise(self, owner, source):
        pin = owner.pin()
        prior, edges = p.replacements(pin, owner.REVIEWED)
        name = next(iter(edges[-1][1]))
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
                _, chain = p.replacements(extended, owner.REVIEWED)
                self.assertEqual(chain[-1][1][name], pin["files"][name])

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

    def test_kernel(self):
        self.exercise(nc.kernel, args.kernel)

    def test_net(self):
        if args.net is None:
            self.skipTest("supply --net to test NovaNet")
        self.exercise(nc.net, args.net)

    def test_drivers(self):
        self.exercise(nc.drivers, args.drivers)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("kernel", "drivers", "scratch"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--net", type=Path)
    args = cli.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
