#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Print an explicit candidate lock. Assembly must still verify the entire chain."""
import argparse
from pathlib import Path
import re
import sys

import novacoreutils as nc

p = nc.projection


def candidate(owner, repo, parent, child, names):
    lock = owner.pin()
    nc.require(lock["commit"] == parent and re.fullmatch("[0-9a-f]{40}", child), "explicit revisions")
    nc.require(names and len(set(names)) == len(names), "unique imports only")
    p.independent(repo, nc.git)
    raw = nc.git(repo, "cat-file", "commit", child)
    tree = raw.splitlines()[0].removeprefix(b"tree ").decode()
    before = p.listing(repo, parent, lock["tree"], nc.git)
    after = p.listing(repo, child, tree, nc.git)
    p.check_edge(repo, parent, child, before, after, names, nc.git)
    if lock.get("format") != p.CHAIN:
        nc.require(p.digest(p.canonical(lock)) == owner.REVIEWED, "unreviewed starting lock")
        meta = {k: v for k, v in lock.items() if k not in p.DELIVERY}
        lock = {k: lock[k] for k in p.DELIVERY} | dict(
            format=p.CHAIN, anchor=dict(sha256=owner.REVIEWED, metadata=meta), steps=[])
    # Un nom absent du verrou est un ajout : sa version antérieure est null.
    old = {n: lock["files"].get(n) for n in names}
    lock["steps"].append(dict(commit=parent, tree=lock["tree"], previous=old))
    lock.update(commit=child, tree=tree)
    for name in names:
        mode, blob = after[name]
        data = nc.git(repo, "cat-file", "blob", blob)
        if old[name] is None:
            # Ajouts limités au noyau, dont le périmètre est défini par owned().
            nc.require(owner is nc.kernel and name not in before and owner.owned(name) and mode == "100644",
                       f"addition {name}")
            lock["files"][name] = dict(mode=mode, role="kernel", blob=blob,
                                       bytes=len(data), sha256=p.digest(data))
            p.match(name, lock["files"][name], data)
            continue
        nc.require(before[name] == (mode, old[name]["blob"]), f"mode or predecessor {name}")
        lock["files"][name] = dict(old[name], blob=blob, bytes=len(data), sha256=p.digest(data))
        p.match(name, lock["files"][name], data)
    p.replacements(lock, owner.REVIEWED)
    return p.canonical(lock)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("owner", choices=("kernel", "drivers", "net"))
    cli.add_argument("repo", type=Path)
    cli.add_argument("parent")
    cli.add_argument("child")
    cli.add_argument("paths", nargs="+")
    a = cli.parse_args()
    sys.stdout.buffer.write(candidate(getattr(nc, a.owner), a.repo, a.parent, a.child, a.paths))
