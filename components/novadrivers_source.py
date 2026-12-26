# SPDX-License-Identifier: MIT
"""Verified private driver inputs. The shared MIT notice is supplied by the SDK."""
import json
from pathlib import Path
import re
import stat

import projection_source as projection

LOCK = Path(__file__).resolve().with_name("novadrivers.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaDrivers.git"
NOTICE = "novaOS/LICENSE"
CHAINS = (projection.CHAIN, projection.GROWTH)
# Added files are accepted, each one named by its commit in the lock.
GROWS = True
DIRECTORIES = ("novaOS",)
REVIEWED = "86780e72329dadf8901e6e9ff5e17b392e2940b8b6e90c0ee6e948c709bac730"
# These subtrees contain only driver inputs and the three original NovaOS reports.
# Other directories are mixed. Bind their immediate neighbours at assembly time.
PRIVATE = ("libs/catalogue-pilotes", "libs/gestionnaire-pilotes", "user/ethernet-pci",
           "user/gestionnaire-4d", "user/killer-e2400", "user/virtio_net",
           "tests/killer_e2400/paquet", "libs/xhci", "user/usb",
           "tests/xhci-banc", "tests/xhci-pilote", "tests/xhci-stockage")
REPORTS = {"libs/catalogue-pilotes/qualification.txt",
           "libs/catalogue-pilotes/qualification-4b1.txt",
           "libs/gestionnaire-pilotes/qualification.txt"}


def require(ok, message):
    if not ok:
        raise ValueError(f"NovaDrivers: {message}")


def owned(name):
    # The delivered novaOS subtree is NovaDrivers' alone. Its notice is not an import.
    return name.startswith("novaOS/") and name != NOTICE


def lineage(lock):
    return projection.replacements(lock, REVIEWED, growth=True)


def pin():
    require(not LOCK.is_symlink() and LOCK.is_file(), "missing or linked lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=projection.unique)
    base = lock
    if lock.get("format") in CHAINS:
        base, _ = lineage(lock)
    require(set(base) == projection.DELIVERY, "lock fields")
    require(lock["repository"] == URL, "repository")
    for key in ("commit", "tree", "projection", "projection_tree"):
        require(re.fullmatch("[0-9a-f]{40}", lock[key]), key)
    for key in ("inventory_sha256", "manifest_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", lock[key]), key)
    files = lock["files"]
    require(len(base["files"]) == 165 and base["files"].keys() <= files.keys()
            and set(lock["notices"]) == {NOTICE} and NOTICE not in files, "scope")
    require(len({n.casefold() for n in files}) == len(files), "case alias")
    rows = files | lock["notices"]
    raw = projection.canonical(base["files"] | base["notices"])
    require(projection.digest(raw) == lock["inventory_sha256"], "inventory")
    for name, row in rows.items():
        require(name.startswith("novaOS/") and all(
            re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in (".", "..")
            and part.lower() != ".git" for part in name.split("/")), name)
        require(row["role"] == ("notice" if name == NOTICE else "drivers"), name)
        require(row["mode"] in ("100644", "100755") and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"])
                and type(row["bytes"]) is int and row["bytes"] >= 0, name)
    return lock


def distinct(lock, kit, kernel):
    # All Drivers paths start with novaOS/, disjoint from novaFS/ and components/.
    # Reject aliases and file/directory conflicts as well as exact overlaps.
    others = {s.lower() for s in (*kit["files"], *kernel["files"], *kernel["notices"])}
    parents = {str(p) for s in others for p in Path(s).parents}
    reserved = others | parents
    for name in lock["files"]:
        require(name.startswith("novaOS/"), f"overlapping import {name}")
        path = name.lower()
        require(path not in reserved and all(str(p) not in others for p in Path(path).parents),
                f"overlapping import {name}")
    row = lock["notices"][NOTICE]
    require({k: v for k, v in row.items() if k != "role"} == kit["files"][NOTICE], "SDK notice")


def neighbours(root, files):
    # Record names and types, not ownership of unrelated integrator inputs.
    # Inspect only directories on an imported path, below novaOS/. Build products
    # and caches belong outside them. A new sibling requires a fresh assembly.
    dirs = {str(p) for s in files for p in Path(s).parents if len(p.parts) >= 2}
    expected = dirs | files.keys() | {"novaOS"}
    adjacent = {}
    seen = set()
    # Also visit the two ancestors to check the spelling of novaOS and its
    # children. Unrelated siblings here include normal build outputs.
    for directory in ["", "novaOS", *sorted(dirs)]:
        for path in (root / directory).iterdir():
            name = path.relative_to(root).as_posix()
            if name in expected:
                seen.add(name)
                continue
            if directory in ("", "novaOS"):
                continue
            rel = path.relative_to(root / "novaOS").as_posix()
            require(rel in REPORTS or not rel.startswith(tuple(p + "/" for p in PRIVATE)),
                    f"extra path {name}")
            mode = path.lstat().st_mode
            require(stat.S_ISREG(mode) or stat.S_ISDIR(mode), f"unexpected type {name}")
            adjacent[name] = "directory" if stat.S_ISDIR(mode) else "file"
    require(seen == expected, "non-canonical path spelling")
    return projection.digest(json.dumps(adjacent, sort_keys=True).encode())


def checked_receipt(root, lock):
    root = root.resolve(strict=True)
    projection.check_files(root, lock)
    result = (projection.chain_receipt(lock, LOCK, *lineage(lock))
              if lock.get("format") in CHAINS else projection.receipt(lock, LOCK))
    return dict(result, neighbours_sha256=neighbours(root, lock["files"]))


def export(repo, root, lock, git):
    # The entire delivered novaOS subtree must equal the projected subtree.
    if lock.get("format") in CHAINS:
        base, edges = lineage(lock)
        projection.install_chain(repo, root, base, edges, git, owned, DIRECTORIES)
    else:
        projection.install(repo, root, lock, git, owned, DIRECTORIES)
    return checked_receipt(root, lock)


# The cross-component retirement bench belongs to the integrator. Only the
# successor's validation.rs includes it. Bind its exact object to that revision.
BENCH = "novaOS/tests/ethernet_pci/fin_bail.rs"


def bind_bench(root, lock, revision, receipt, proof):
    if lock.get("format") not in CHAINS:
        return receipt
    path = root / BENCH
    require(BENCH not in lock["files"] and path.resolve(strict=True) == path and path.is_file()
            and path.stat().st_nlink == 1 and not path.stat().st_mode & 0o111, "integrator bench")
    data = path.read_bytes()
    row = dict(mode="100644", blob=projection.oid("blob", data), bytes=len(data),
               sha256=projection.digest(data), owner="NovaOS")
    projection.verify_neighbours(revision, {BENCH}, {BENCH: row}, proof, require)
    return dict(receipt, history=proof, integrator={BENCH: row})


def bench_proof(source, revision, lock, git):
    if lock.get("format") in CHAINS:
        return projection.history_proof(source, revision, {BENCH}, git)
    return None
