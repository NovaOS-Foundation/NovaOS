# SPDX-License-Identifier: MIT
"""Verified NovaKernel inputs. Only the reviewed integration lock selects versions."""
import json
from pathlib import Path
import re

import projection_source as projection
from projection_source import match, unique


LOCK = Path(__file__).resolve().with_name("novakernel.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaKernel.git"
DIRECTORIES = ("novaOS/kernel", "novaOS/boot/diagnostic-5u")
SHARED = "novaOS/boot/diagnostic-5e/topologie5i.rs"
NOTICE = "novaOS/licenses/"


def require(ok, message):
    if not ok:
        raise ValueError(f"NovaKernel: {message}")


def owned(name):
    return name == SHARED or any(name.startswith(d + "/") for d in DIRECTORIES)


FIELDS = {"repository", "commit", "tree", "projection", "projection_tree",
          "inventory_sha256", "manifest_sha256", "files", "notices"}
FORMAT = "novakernel-replacements-v1"
BASE = "f3efc891e01352b49225941d15b74cb28be73910"
BASE_DIGEST = "b94b3de897d5d4939f1dca52ce432bc85707347a8ff2f1feeef0fac07b228607"


CHAINS = (projection.CHAIN, projection.GROWTH)
GROWS = True
# Empreinte du verrou relu, avec les identifiants de la copie publiée des commits.
REVIEWED = "41187bc8e50919be15a46f1a815c5431a3ff87534c6abafec6017b29e445f6c9"


def lineage(lock):
    prior, edges = projection.replacements(lock, REVIEWED, growth=True)
    base = predecessor(prior)
    require(base is not None, "expected the reviewed v1 predecessor")
    return base, [(prior, prior["previous"]), *edges]


def predecessor(lock):
    """Invert the replacements and compare the entire lock with the reviewed base."""
    require(isinstance(lock, dict), "lock object")
    if lock.get("format") in CHAINS:
        return lineage(lock)[0]
    if set(lock) == FIELDS:
        return None
    require(set(lock) == FIELDS | {"format", "base", "previous"} and lock["format"] == FORMAT,
            "unknown lock schema")
    base, old = lock["base"], lock["previous"]
    require(isinstance(base, dict) and set(base) == {"commit", "tree", "lock_sha256"}
            and base["commit"] == BASE and base["lock_sha256"] == BASE_DIGEST, "historical anchor")
    require(isinstance(old, dict) and old and isinstance(lock["files"], dict)
            and old.keys() <= lock["files"].keys(),
            "only named source replacements supported")
    historical = {k: lock[k] for k in FIELDS}
    historical.update(commit=BASE, tree=base["tree"], files=lock["files"] | old)
    raw = (json.dumps(historical, indent=2, sort_keys=True) + "\n").encode()
    require(projection.digest(raw) == BASE_DIGEST, "historical lock mismatch")
    for name, before in old.items():
        now = lock["files"][name]
        require(before["mode"] == now["mode"] and before["blob"] != now["blob"],
                f"expected content-only replacement {name}")
    return historical


def pin():
    require(not LOCK.is_symlink() and LOCK.is_file(), "missing or linked lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=unique)
    base = predecessor(lock) or lock
    require(lock["repository"] == URL, "repository")
    for field in ("commit", "tree", "projection", "projection_tree"):
        require(re.fullmatch("[0-9a-f]{40}", lock[field]), field)
    for field in ("inventory_sha256", "manifest_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", lock[field]), field)
    files, notices = lock["files"], lock["notices"]
    require(len(base["files"]) == 252 and base["files"].keys() <= files.keys()
            and SHARED in files and len(notices) == 9, "scope")
    require(len({n.casefold() for n in files | notices}) == len(files) + len(notices), "case alias")
    require(not files.keys() & notices.keys(), "two owners")
    for name, row in (files | notices).items():
        require(all(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in (".", "..", ".git")
                    for part in name.split("/")), name)
        require(set(row) == {"role", "mode", "blob", "bytes", "sha256"} and type(row["bytes"]) is int, name)
        imported = name in files
        require(owned(name) if imported else name == "novaOS/LICENSE" or name.startswith(NOTICE), name)
        require(row["role"] == ("kernel" if imported else "notice"), name)
        require(row["mode"] in ("100644", "100755") and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]) and row["bytes"] >= 0, name)
    return lock


def receipt(lock):
    if lock.get("format") in CHAINS:
        return projection.chain_receipt(lock, LOCK, *lineage(lock))
    result = projection.receipt(lock, LOCK)
    if "format" in lock:
        result["replacements"] = {
            name: {"before": row, "after": lock["files"][name]}
            for name, row in result.pop("previous").items()
        }
    return result


def check(root, lock):
    root = root.resolve(strict=True)
    projection.check_files(root, lock)
    # Do not silently skip inaccessible directories or allow a second module.
    def visit(directory):
        for path in directory.iterdir():
            name = path.relative_to(root).as_posix()
            require(not path.is_symlink(), f"link {name}")
            if path.is_dir():
                require(any(n.startswith(name + "/") for n in lock["files"]), f"extra directory {name}")
                visit(path)
            else:
                require(name in lock["files"], f"extra path {name}")

    for directory in DIRECTORIES:
        visit(root / directory)


def export(repo, root, lock, git):
    if lock.get("format") in CHAINS:
        base, edges = lineage(lock)
    else:
        base = predecessor(lock)
        edges = [(lock, lock["previous"])] if base is not None else []
    if base is None:
        projection.install(repo, root, lock, git, owned, DIRECTORIES)
    else:
        projection.install_chain(repo, root, base, edges, git, owned, DIRECTORIES)
    check(root, lock)
