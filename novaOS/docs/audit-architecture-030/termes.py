# SPDX-License-Identifier: MIT
"""Compter des occurrences dans les objets épinglés. Aucun extrait ni verdict."""
import json
import re
from collections import Counter
from verifier import HERE, check, git

terms = """watchdog bert apei mce ghes aer numa srat slit pptt smt xsave oom outofmemory
runtime_services xhci s3 suspend hibernate ntp ptp drbg rdseed rdrand virtio_rng rollback
rollback_index secureboot hotplug flr ipmi ecc tls ssh firewall cron posix rustc clang""".split()
pattern = re.compile(rb"(?<![a-z0-9])(" + b"|".join(t.encode() for t in terms) + rb")(?![a-z0-9])", re.I)


def count(repo, pin):
    entries = git(repo, "ls-tree", "-rz", pin["commit"]).split(b"\0")
    ids = []
    for entry in filter(None, entries):
        meta, name = entry.split(b"\t", 1)
        if name.startswith(b"novaOS/docs/api-publiques/"):
            continue
        if name.endswith((b".rs", b".c", b".h", b".S", b".cpp", b".swift", b".s")):
            ids.append(meta.split()[2])
    check(len(ids) == pin["sample"], repo)
    counts = Counter()
    for oid in ids:
        counts.update(t.decode().lower() for t in pattern.findall(git(repo, "cat-file", "blob", oid.decode())))
    return dict(paths=len(ids), hits={t: counts[t] for t in terms})


if __name__ == "__main__":
    pins = json.loads((HERE / "sources.json").read_text())
    print(json.dumps({r: count(r, p) for r, p in pins.items()}, indent=2))
