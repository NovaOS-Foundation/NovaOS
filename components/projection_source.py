# SPDX-License-Identifier: MIT
"""Byte, mode and Git object checks shared by pinned projections."""
import hashlib
import json
from pathlib import Path
import stat


def require(ok, message):
    if not ok:
        raise ValueError(f"Projection: {message}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def oid(kind, data):
    return hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def receipt(lock, path):
    return {**{k: v for k, v in lock.items() if k not in ("files", "notices")},
            "files": len(lock["files"]), "notices_checked": len(lock["notices"]),
            "lock_sha256": digest(path.read_bytes())}


def match(name, row, data):
    require(len(data) == row["bytes"] and digest(data) == row["sha256"]
            and oid("blob", data) == row["blob"], f"content {name}")


def check_files(root, lock):
    root = root.resolve(strict=True)
    for name, row in (lock["files"] | lock["notices"]).items():
        path = root / name
        require(path.resolve(strict=True) == path, f"linked path {name}")
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        expected = 0o111 if row["mode"] == "100755" else 0
        require(info.st_mode & 0o7111 == expected, f"mode {name}")
        match(name, row, path.read_bytes())


def history_proof(repo, revision, paths, git):
    # Keep only commit and directory metadata in the private receipt. No
    # excluded source blob is needed, even for an offline pre-compiler check.
    parents = {p.as_posix() for name in paths for p in Path(name).parents}
    trees = {p: git(repo, "cat-file", "tree", revision + (":" + p if p != "." else "^{tree}")).hex()
             for p in sorted(parents)}
    return dict(commit=git(repo, "cat-file", "commit", revision).hex(), trees=trees)


def children(raw, require):
    result = {}
    while raw:
        entry, sep, tail = raw.partition(b"\0")
        require(sep and len(tail) >= 20, "truncated tree")
        mode, sep, name = entry.partition(b" ")
        require(sep and name and b"/" not in name and name not in result, "tree entry")
        result[name] = (mode, tail[:20].hex())
        raw = tail[20:]
    return result


def verify_neighbours(revision, paths, entries, proof, require):
    require(isinstance(proof, dict) and set(proof) == {"commit", "trees"}, "history proof")
    commit = bytes.fromhex(proof["commit"])
    require(oid("commit", commit) == revision and commit.startswith(b"tree "), "revision proof")
    expected = commit.split(b"\n", 1)[0][5:].decode("ascii")
    parents = {p for name in paths for p in Path(name).parents}
    require(set(proof["trees"]) == {p.as_posix() for p in parents}, "tree proof scope")
    verified = {}
    for parent in sorted(parents, key=lambda p: len(p.parts)):
        if parent != Path("."):
            mode, expected = verified[parent.parent].get(parent.name.encode(), (None, None))
            require(mode == b"40000", f"integrator directory {parent}")
        raw = bytes.fromhex(proof["trees"][parent.as_posix()])
        require(oid("tree", raw) == expected, f"tree proof {parent}")
        verified[parent] = children(raw, require)
    for name in paths:
        path = Path(name)
        require(verified[path.parent].get(path.name.encode()) == (b"100644", entries[name]["blob"]),
                f"integrator object {name}")


def listing(repo, commit, tree, git, checked=None):
    """List one commit. `checked` remembers tree objects already hashed in this run."""
    raw = git(repo, "cat-file", "commit", commit)
    require(oid("commit", raw) == commit and raw.startswith(b"tree " + tree.encode() + b"\n"),
            "wrong commit or tree")
    rows = {}
    trees = {tree}
    for entry in git(repo, "ls-tree", "-rtz", tree).split(b"\0"):
        if not entry:
            continue
        spec, name = entry.decode().split("\t", 1)
        mode, kind, value = spec.split()
        require(name not in rows, f"duplicate {name}")
        if kind == "tree":
            require(mode == "040000", name)
            trees.add(value)
        else:
            require(kind == "blob" and mode in ("100644", "100755"), name)
        rows[name] = (mode, value)
    checked = set() if checked is None else checked
    for value in trees - checked:
        require(oid("tree", git(repo, "cat-file", "tree", value)) == value, "tree integrity")
        checked.add(value)
    return rows


def verified_listing(repo, lock, git, owned, directories_exact, *, inventory_key=None):
    require(not git(repo, "rev-parse", "--show-prefix").strip(), "expected repository root")
    delivery = listing(repo, lock["commit"], lock["tree"], git)
    projection = listing(repo, lock["projection"], lock["projection_tree"], git)
    git(repo, "merge-base", "--is-ancestor", lock["projection"], lock["commit"])
    rows = lock["files"] | lock["notices"]
    directories = {str(p) for name in rows for p in Path(name).parents if str(p) != "."}
    require(projection.keys() == rows.keys() | directories, "unexpected projection paths")
    require(all(delivery.get(n) == spec for n, spec in projection.items()
                if n not in directories or n in directories_exact), "delivery differs from projection")
    require({n for n in delivery if owned(n)} == {n for n in projection if owned(n)}, "delivery scope")

    def blob(name):
        mode, value = delivery[name]
        data = git(repo, "cat-file", "blob", value)
        require(mode == "100644" and oid("blob", data) == value, name)
        return data

    inventory = blob("migration/inventory.json")
    parsed = json.loads(inventory, object_pairs_hook=unique)
    selected = parsed if inventory_key is None else parsed[inventory_key]
    require(digest(inventory) == lock["inventory_sha256"] and selected == rows, "inventory")
    require(digest(blob("migration/SHA256SUMS")) == lock["manifest_sha256"], "manifest")
    return delivery


def verified_files(repo, lock, delivery, git):
    for name, row in (lock["files"] | lock["notices"]).items():
        require(delivery[name] == (row["mode"], row["blob"]), f"mode or blob {name}")
        data = git(repo, "cat-file", "blob", row["blob"])
        match(name, row, data)
        yield name, data


def write_file(root, name, row, data):
    dest = root / name
    require(dest.resolve() == dest, f"linked destination {name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)
    dest.chmod(int(row["mode"], 8) & 0o777)


def install(repo, root, lock, git, owned, directories_exact, *, inventory_key=None):
    delivery = verified_listing(repo, lock, git, owned, directories_exact, inventory_key=inventory_key)
    for name, data in verified_files(repo, lock, delivery, git):
        if name in lock["files"]:
            write_file(root, name, lock["files"][name], data)


# Explicit opt-in by Kernel, Drivers, Net and Auth. Each edge replaces existing
# blobs in a single-parent commit. No additions, mode/role changes or notices.
CHAIN = "nova-source-replacements-v2"
# Same chain for owners that opt in (Kernel, Drivers, Shell). A null predecessor names an added
# file. "outside" names changes to paths that NovaOS never imports. Each commit
# still declares every changed path. Removals and mode changes stay refused.
GROWTH = "nova-source-successors-v3"
DELIVERY = {"repository", "commit", "tree", "projection", "projection_tree",
            "inventory_sha256", "manifest_sha256", "files", "notices"}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def replacements(lock, anchor, *, growth=False):
    """Recover the exact reviewed predecessor, including its legacy schema."""
    import re
    require(set(lock) == DELIVERY | {"format", "anchor", "steps"}
            and lock["format"] in ((CHAIN, GROWTH) if growth else (CHAIN,)), "replacement schema")
    growth = lock["format"] == GROWTH
    origin = lock["anchor"]
    require(isinstance(origin, dict) and set(origin) == {"sha256", "metadata"}
            and origin["sha256"] == anchor and isinstance(origin["metadata"], dict)
            and not (set(origin["metadata"]) & DELIVERY), "replacement anchor")
    steps = lock["steps"]
    require(type(steps) is list and steps, "missing replacement steps")
    current = {k: lock[k] for k in DELIVERY}
    edges = []
    for step in reversed(steps):
        require(isinstance(step, dict) and set(step) - ({"outside"} if growth else set())
                == {"commit", "tree", "previous"}, "replacement step")
        outside = step.get("outside", [])
        require(type(outside) is list and all(type(n) is str for n in outside)
                and outside == sorted(set(outside)) and (outside or "outside" not in step), "outside paths")
        for field in ("commit", "tree"):
            for value in (step[field], current[field]):
                require(type(value) is str and re.fullmatch("[0-9a-f]{40}", value), field)
            require(step[field] != current[field], "empty replacement")
        old, files = step["previous"], current["files"]
        require(type(old) is dict and old and type(files) is dict and old.keys() <= files.keys(),
                "expected named replacements")
        for name, before in old.items():
            after = files[name]
            require(before is not None or growth, "addition outside replacement format")
            for row in (after,) if before is None else (before, after):
                require(type(row) is dict and set(row) == {"mode", "role", "blob", "bytes", "sha256"}
                        and type(row["bytes"]) is int and row["bytes"] >= 0
                        and type(row["blob"]) is str and re.fullmatch("[0-9a-f]{40}", row["blob"])
                        and type(row["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
                        f"replacement row {name}")
            require(before is None or before["mode"] == after["mode"] and before["role"] == after["role"]
                    and before["blob"] != after["blob"], f"content-only replacement {name}")
        edges.append((dict(current, outside=outside), old))
        kept = {n: row for n, row in (files | old).items() if row is not None}
        current = dict(current, commit=step["commit"], tree=step["tree"], files=kept)
    prior = current | origin["metadata"]
    require(digest(canonical(prior)) == anchor, "reviewed predecessor mismatch")
    return prior, list(reversed(edges))


def chain_receipt(lock, path, base, edges):
    result = receipt(lock, path)
    del result["steps"]
    result["base"] = dict(commit=base["commit"], tree=base["tree"],
                          lock_sha256=digest(canonical(base)))
    result["lineage"] = []
    parent = base["commit"]
    for child, old in edges:
        changes = {n: dict(before=row, after=child["files"][n]) for n, row in old.items()}
        entry = dict(parent=parent, commit=child["commit"], tree=child["tree"], replacements=changes)
        if child.get("outside"):
            entry["outside"] = child["outside"]
        result["lineage"].append(entry)
        parent = child["commit"]
    return result


def independent(repo, git):
    import os
    for name in ("objects/info/alternates", "info/grafts", "shallow"):
        path = repo / os.fsdecode(git(repo, "rev-parse", "--git-path", name).removesuffix(b"\n"))
        require(not os.path.lexists(path), f"external or incomplete history: {name}")


def check_edge(repo, parent, child, original, current, old, git, outside=()):
    headers = git(repo, "cat-file", "commit", child).split(b"\n\n", 1)[0].splitlines()
    require([h for h in headers if h.startswith(b"parent ")] ==
            [b"parent " + parent.encode()], "expected one direct child of the reviewed delivery")
    named = set(old) | set(outside)
    ancestors = {p.as_posix() for n in named for p in Path(n).parents if p != Path(".")}
    added = {n for n, row in old.items() if row is None}
    require(original.keys() <= current.keys() and not added & original.keys()
            and current.keys() - original.keys() <= added | set(outside) | ancestors,
            "addition or removal outside replacement format")
    changed = {n for n in current if current[n] != original.get(n)}
    require(not set(old) & set(outside) and changed == named | ancestors and all(current[p][0] == "040000" for p in ancestors),
            "undeclared tree change or incomplete delta")


def install_chain(repo, root, base, edges, git, owned, directories):
    independent(repo, git)
    original = verified_listing(repo, base, git, owned, directories)
    # Verify even superseded inputs. Stream objects individually.
    for _ in verified_files(repo, base, original, git):
        pass
    parent, checked = base, set()
    for child, old in edges:
        outside = child.get("outside", ())
        require(not any(owned(n) or n in child["notices"] or n.startswith("migration/") for n in outside),
                "owned path declared outside")
        current = listing(repo, child["commit"], child["tree"], git, checked)
        check_edge(repo, parent["commit"], child["commit"], original, current, old, git, outside)
        for name, before in old.items():
            row = child["files"][name]
            require(parent["files"].get(name) == before and current[name] == (row["mode"], row["blob"]),
                    f"successor mode or blob {name}")
            match(name, row, git(repo, "cat-file", "blob", row["blob"]))
        parent, original = child, current
    for name, data in verified_files(repo, parent, original, git):
        if name in parent["files"]:
            write_file(root, name, parent["files"][name], data)
