# SPDX-License-Identifier: MIT
"""Import one reviewed NovaSDK delivery from local Git objects only.

The original extraction (`inventory.json`, 123 files) stays the fixed anchor.
`current.json` in the delivery lists the present sources, additions included.
Refresh the lock with: python3 -B components/novasdk_source.py REPO COMMIT
"""
import hashlib
import json
from pathlib import Path
import re
import stat

LOCK = Path(__file__).resolve().with_name("novasdk.lock.json")
FORMAT = "novasdk-delivery-v2"
# Reviewed extraction. A delivery must descend from it and keep all its paths.
ANCHOR = "df8e59aafca7ca75aa57413f09644721fd7a99ec"
HISTORY = "96592451e80c5bbfd04e15d4f664da28ab18504725e0856668a862224306887f"
FIELDS = {"format", "repository", "commit", "tree", "projection", "projection_tree", "source",
          "dependencies", "inventory_sha256", "current_sha256", "files"}
UPKEEP = ("AGENTS.md", "LICENSE", "README.md", "README.en.md")
URL = "https://github.com/NovaOS-Foundation/NovaSDK.git"


def require(ok, reason):
    if not ok:
        raise ValueError(f"NovaSDK: {reason}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(files):
    return (json.dumps(files, indent=2, sort_keys=True) + "\n").encode()


def delivered(name):
    return name not in UPKEEP and not name.startswith(("migration/", "tools/"))


def pin():
    require(not LOCK.is_symlink(), "linked lock")
    data = json.loads(LOCK.read_bytes())
    require(set(data) == FIELDS and data["format"] == FORMAT, "lock schema")
    require(data["repository"] == URL, "repository")
    for field in ("commit", "tree", "projection", "projection_tree", "source"):
        require(re.fullmatch("[0-9a-f]{40}", data[field]), field)
    require(data["dependencies"] == {n: digest((LOCK.parent / n).read_bytes())
            for n in ("novacoreutils.lock.json", "novafs.lock.json")}, "integration locks")
    files = data["files"]
    require(data["inventory_sha256"] == HISTORY and digest(canonical(files)) == data["current_sha256"],
            "inventory")
    for name, row in files.items():
        require(all(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in (".", "..")
                    for part in name.split("/")), name)
        require(delivered(name) and set(row) == {"mode", "blob", "bytes", "sha256"}
                and row["mode"] in ("100644", "100755") and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]) and type(row["bytes"]) is int, name)
    return data


def receipt(lock):
    return {**{k: v for k, v in lock.items() if k != "files"},
            "files": len(lock["files"]), "lock_sha256": digest(LOCK.read_bytes())}


def check(root, lock):
    root = root.resolve(strict=True)
    for name, row in lock["files"].items():
        path = root / name
        require(path.resolve(strict=True) == path, f"link {name}")
        info = path.stat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        mode = "100755" if info.st_mode & 0o111 else "100644"
        require(mode == row["mode"] and info.st_size == row["bytes"]
                and digest(path.read_bytes()) == row["sha256"], f"mode or bytes {name}")
    # Disallow shadow modules or build scripts inside wholly imported source trees.
    for prefix in ("novaOS/abi", "novaOS/libs/nova-system"):
        for path in (root / prefix).rglob("*"):
            require(not path.is_symlink() and
                    (path.is_dir() or path.relative_to(root).as_posix() in lock["files"]),
                    f"unexpected input {path}")


def entries(repo, rev, git):
    listing = {}
    for record in git(repo, "ls-tree", "-rz", rev).split(b"\0"):
        if record:
            spec, name = record.split(b"\t", 1)
            listing[name.decode()] = spec
    return listing


def specs(files):
    return {name: (row["mode"] + " blob " + row["blob"]).encode() for name, row in files.items()}


def delivery_files(repo, lock, git):
    """Check the whole delivery against its two manifests. Return the present one."""
    require(not git(repo, "rev-parse", "--show-prefix").strip(), "expected repository root")
    delivery, projection = lock["commit"], lock["projection"]
    for rev, tree in ((delivery, lock["tree"]), (projection, lock["projection_tree"])):
        require(git(repo, "cat-file", "-t", rev) == b"commit\n", "expected commit")
        require(git(repo, "rev-parse", rev + "^{tree}").decode().strip() == tree, "wrong tree")
    for older, newer in ((projection, ANCHOR), (ANCHOR, delivery)):
        git(repo, "merge-base", "--is-ancestor", older, newer)
    raw = git(repo, "cat-file", "blob", delivery + ":migration/inventory.json")
    require(digest(raw) == lock["inventory_sha256"], "historical manifest")
    history = json.loads(raw)
    raw = git(repo, "cat-file", "blob", delivery + ":migration/current.json")
    files = json.loads(raw)
    require(raw == canonical(files) and history.keys() <= files.keys(), "current manifest")
    provenance = json.loads(git(repo, "cat-file", "blob", delivery + ":migration/source.lock.json"))
    require((provenance["revision"], provenance["projection"], provenance["tree"]) ==
            (lock["source"], projection, lock["projection_tree"]), "source provenance")
    require(entries(repo, projection, git) == specs(history), "projection entries")
    # Any delivered path missing from the manifest is refused, not ignored.
    require({n: s for n, s in entries(repo, delivery, git).items() if delivered(n)} == specs(files),
            "delivery entries")
    return files


def export(repo, root, lock, git):
    files = delivery_files(repo, lock, git)
    require(digest(canonical(files)) == lock["current_sha256"] and files == lock["files"], "manifest")
    for name, row in lock["files"].items():
        path = root / name
        require(path.resolve() == path and not path.is_symlink(), f"unsafe destination {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        data = git(repo, "cat-file", "blob", row["blob"])
        require(digest(data) == row["sha256"], f"object {name}")
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o755 if row["mode"] == "100755" else 0o644)
    check(root, lock)


def refresh(repo, commit, git):
    """Candidate lock for a reviewed descendant of the present delivery."""
    lock = json.loads(LOCK.read_bytes())
    require(re.fullmatch("[0-9a-f]{40}", commit), "explicit full revision")
    lock.update(format=FORMAT, commit=commit,
                tree=git(repo, "rev-parse", commit + "^{tree}").decode().strip(),
                dependencies={n: digest((LOCK.parent / n).read_bytes()) for n in lock["dependencies"]})
    lock["files"] = delivery_files(repo, lock, git)
    lock["current_sha256"] = digest(canonical(lock["files"]))
    return canonical(lock)


if __name__ == "__main__":
    import sys
    import novacoreutils
    if len(sys.argv) != 3:
        raise SystemExit("usage: novasdk_source.py REPO COMMIT")
    data = refresh(Path(sys.argv[1]).resolve(strict=True), sys.argv[2], novacoreutils.git)
    LOCK.write_bytes(data)
