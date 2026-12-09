# SPDX-License-Identifier: MIT
"""Compare the measured ELF pairs. No execution, normalization or file changes."""
import hashlib
import json
from pathlib import Path
import struct
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def loads(data):
    require(data[:6] == b"\x7fELF\x02\x01", "ELF64 LE")
    entry, table = struct.unpack_from("<QQ", data, 24)
    size, count = struct.unpack_from("<HH", data, 54)
    require(size == 56 and count and table + size * count <= len(data), "program table")
    rows = []
    for index in range(count):
        fields = struct.unpack_from("<II6Q", data, table + size * index)
        kind, flags, offset, addr, _, length, memory, _ = fields
        if kind == 1:
            require(length <= memory and offset + length <= len(data), "load extent")
            rows.append((fields, sha(data[offset:offset + length])))
    require(any(flags & 1 and addr <= entry < addr + length
                for (_, flags, _, addr, _, length, _, _), _ in rows), "entry")
    return data[18:20], entry, rows


def compare(before, after):
    result = {}
    for name in ("products/arm", "products/x86", "products/modele.elf", "products/q35",
                 "OS-build/passif/photo-decodeurs", "OS-build/passif/live-admission-a8"):
        pair = [(root / name).read_bytes() for root in (before, after)]
        first, second = map(loads, pair)
        same = name != "products/q35"
        require((first == second) == same, name + " PT_LOAD")
        row = dict(raw=list(map(sha, pair)), same_loads=same)
        if name.endswith(".elf"):
            require(pair[0] == pair[1], name)
        else:
            stripped = [(root / (name + ".stripped")).read_bytes() for root in (before, after)]
            require((stripped[0] == stripped[1]) == same, name + " stripped")
            row["stripped"] = list(map(sha, stripped))
        result[name] = row
    return result


if __name__ == "__main__":
    old, new = map(Path, sys.argv[1:])
    print(json.dumps(compare(old, new), sort_keys=True, indent=2))
