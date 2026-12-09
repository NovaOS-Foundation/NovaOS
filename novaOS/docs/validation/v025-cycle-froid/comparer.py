#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare the two retained lab directories for this revision and toolchain."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def segments(data):
    require(data[:6] == b"\x7fELF\x02\x01", "expected little-endian ELF64")
    entry, start = struct.unpack_from("<QQ", data, 24)
    size, count = struct.unpack_from("<HH", data, 54)
    require(size == 56 and count > 0, "program headers")
    loads = []
    for i in range(count):
        kind, flags, offset, va, pa, length, memory, align = struct.unpack_from(
            "<II6Q", data, start + size * i)
        if kind == 1:
            require(length <= memory and offset + length <= len(data), "load range")
            loads.append((offset, length, va, pa, memory, flags, align))
    require(any(segment[5] & 1 for segment in loads), "no executable segment")
    return entry, loads


def source_offsets(before, after, old_source, new_source):
    # Decode the Rust file pointer, length, line and column. Only the line
    # changes. Compare both source lines instead of masking the whole section.
    require(segments(before) == segments(after) and len(before) == len(after), "optical layout")
    _, loads = segments(before)
    rows = []
    for i, (a, b) in enumerate(zip(before, after)):
        if a == b:
            continue
        require(i >= 16 and any(o <= i-16 and i+8 <= o+n and flags == 4
                                for o, n, _, _, _, flags, _ in loads), "not read-only data")
        addr, length, line, col = struct.unpack_from("<QQII", before, i-16)
        offsets = [o + addr - va for o, n, va, *_ in loads if va <= addr and addr+length <= va+n]
        require(len(offsets) == 1, "file pointer")
        pos = offsets[0]
        require(before[pos:pos+length] == after[pos:pos+length] == b"kernel/src/admission_a8.rs",
                "unexpected source")
        require(struct.unpack_from("<QQII", after, i-16) == (addr, length, line-1, col),
                "unexpected location change")
        require(1 < line <= len(old_source) and line-1 <= len(new_source)
                and old_source[line-1] == new_source[line-2], "different source line")
        rows.append(dict(offset=i, old=line, new=line-1, column=col))
    require(len(rows) == 22, "review any different rendering of the optical kernel")
    return rows


def compare(base, candidate):
    photo = "OS-build/passif/photo-decodeurs"
    src = "system/novaOS/kernel/src/admission_a8.rs"
    old, new = [(root / src).read_bytes().splitlines() for root in (base, candidate)]
    require(old[65] == b'#[cfg(any(feature="photo-decodeurs",feature="novalogs-diagnostic-q35"))]'
            and old[:65] + old[66:] == new, "unexpected diagnostic change")
    rows = {}
    stripped = [(root / (photo + ".stripped")).read_bytes() for root in (base, candidate)]
    optical = source_offsets(*stripped, old, new)
    names = ["products/" + name for name in ("arm", "x86", "q35", "modele.elf")]
    names += [photo, "OS-build/passif/cargo/x86_64-unknown-none/release/inventaire",
              "OS-build/passif/paquets/alx.elf", "OS-build/passif/paquets/e1000e.elf"]
    for name in names + [n + ".stripped" for n in names[:3] + [photo]]:
        a, b = [(root / name).read_bytes() for root in (base, candidate)]
        row = rows[name] = dict(before=sha(a), after=sha(b), identical=a == b)
        if name not in (photo, photo + ".stripped", "products/x86", "products/q35"):
            require(a == b, name)
        require(segments(a) == segments(b), "load layout " + name)
        offsets = [i for start, n, *_ in segments(a)[1] for i in range(start, start+n) if a[i] != b[i]]
        expected = [entry["offset"] for entry in optical] if name.startswith(photo) else []
        require(offsets == expected, "load bytes " + name)
        if offsets:
            require(all((a[i], b[i]) == (stripped[0][i], stripped[1][i]) for i in offsets), name)
        row["changed_load_bytes"] = len(offsets)
    live = "OS-build/passif/live-admission-a8"
    require(not (base / live).exists(), "unexpected baseline product")
    return dict(pairs=rows, locations=optical,
                candidate_only={n: sha((candidate / n).read_bytes()) for n in (live, live+".stripped")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.base, args.candidate), indent=2, sort_keys=True))
