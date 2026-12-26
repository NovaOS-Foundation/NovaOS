#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Print an explicit candidate lock. Assembly must still verify the entire chain."""
import argparse
import json
from pathlib import Path
import re
import sys

import novacoreutils as nc

p = nc.projection


def candidate(owner, repo, parent, child, names, *, lock=None, outside=()):
    lock = owner.pin() if lock is None else lock
    grows = getattr(owner, "GROWS", False)
    nc.require(lock["commit"] == parent and re.fullmatch("[0-9a-f]{40}", child), "explicit revisions")
    nc.require(names and len(set(names)) == len(names)
               and (grows and all(map(owner.owned, names)) or set(names) <= lock["files"].keys()),
               "unique existing imports only")
    nc.require(grows or not outside, "outside paths not supported by this owner")
    p.independent(repo, nc.git)
    raw = nc.git(repo, "cat-file", "commit", child)
    tree = raw.splitlines()[0].removeprefix(b"tree ").decode()
    before = p.listing(repo, parent, lock["tree"], nc.git)
    after = p.listing(repo, child, tree, nc.git)
    old = {n: lock["files"].get(n) for n in names}
    p.check_edge(repo, parent, child, before, after, old, nc.git, outside)
    if lock.get("format") not in (p.CHAIN, p.GROWTH):
        nc.require(p.digest(p.canonical(lock)) == owner.REVIEWED, "unreviewed starting lock")
        meta = {k: v for k, v in lock.items() if k not in p.DELIVERY}
        lock = {k: lock[k] for k in p.DELIVERY} | dict(
            format=p.CHAIN, anchor=dict(sha256=owner.REVIEWED, metadata=meta), steps=[])
    lock = dict(lock, files=dict(lock["files"]), steps=list(lock["steps"]))
    entry = dict(commit=parent, tree=lock["tree"], previous=old)
    if outside:
        entry["outside"] = sorted(outside)
    if outside or None in old.values():
        lock["format"] = p.GROWTH
    lock["steps"].append(entry)
    lock.update(commit=child, tree=tree)
    for name in names:
        mode, blob = after[name]
        if old[name] is None:
            nc.require(name not in before and mode in ("100644", "100755"), f"addition {name}")
            role = next(iter(lock["files"].values()))["role"]
        else:
            nc.require(before[name] == (mode, old[name]["blob"]), f"mode or predecessor {name}")
            role = old[name]["role"]
        data = nc.git(repo, "cat-file", "blob", blob)
        lock["files"][name] = dict(mode=mode, role=role, blob=blob, bytes=len(data), sha256=p.digest(data))
        p.match(name, lock["files"][name], data)
    p.replacements(lock, owner.REVIEWED, **({"growth": True} if grows else {}))
    return p.canonical(lock)


def extend(owner, repo, child, *, report=lambda line: None):
    """Append every single-parent commit up to `child`. Print the delta for review."""
    lock = owner.pin()
    nc.require(re.fullmatch("[0-9a-f]{40}", child), "explicit revision")
    nc.git(repo, "merge-base", "--is-ancestor", lock["commit"], child)
    for commit in nc.git(repo, "rev-list", "--reverse", lock["commit"] + ".." + child).decode().split():
        changed = nc.git(repo, "diff-tree", "--no-commit-id", "--no-renames", "--name-only", "-r", "-z",
                         lock["commit"], commit).decode().split("\0")[:-1]
        names = [n for n in changed if owner.owned(n)]
        outside = [n for n in changed if not owner.owned(n)]
        added = [n for n in names if n not in lock["files"]]
        report(f"{commit[:12]} changed {len(names) - len(added)}, added {added}, outside {outside}")
        nc.require(not any(n in lock["notices"] or n.startswith("migration/") for n in outside),
                   "notice or migration evidence changed")
        lock = json.loads(candidate(owner, repo, lock["commit"], commit, names, lock=lock, outside=outside))
    return p.canonical(lock)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("owner", choices=("kernel", "drivers", "net", "auth", "shell"))
    cli.add_argument("repo", type=Path)
    cli.add_argument("parent")
    cli.add_argument("child")
    cli.add_argument("paths", nargs="*", help="changed imports. Omit to follow every commit from parent to child")
    a = cli.parse_args()
    source = getattr(nc, a.owner)
    if a.paths:
        sys.stdout.buffer.write(candidate(source, a.repo, a.parent, a.child, a.paths))
    else:
        nc.require(source.pin()["commit"] == a.parent, "explicit revisions")
        sys.stdout.buffer.write(extend(source, a.repo, a.child, report=lambda s: print(s, file=sys.stderr)))
