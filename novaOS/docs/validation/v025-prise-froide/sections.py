# SPDX-License-Identifier: MIT
"""Relecture locale des sections allouées des deux ELF du noyau, sans exécution."""
import hashlib
from pathlib import Path
import struct
import sys


def sections(path):
    data = path.read_bytes()
    if data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", data, 18)[0] != 62:
        raise ValueError(path)
    entry, _, table = struct.unpack_from("<QQQ", data, 24)
    step, count, strings = struct.unpack_from("<HHH", data, 58)
    if step != 64 or not 0 < strings < count or table + count * step > len(data):
        raise ValueError(path)
    rows = [struct.unpack_from("<IIQQQQIIQQ", data, table + n * step) for n in range(count)]
    off, size = rows[strings][4:6]
    if off + size > len(data):
        raise ValueError(path)
    names = data[off:off+size]
    result = {}
    for i, kind, flags, addr, off, size, _, _, align, _ in rows:
        if not flags & 2:
            continue
        name = names[i:names.index(b"\0", i)]
        if name in result or (kind != 8 and off + size > len(data)):
            raise ValueError(path)
        # SHT_NOBITS conserve sa géométrie, sans données dans le fichier.
        blob = b"" if kind == 8 else data[off:off+size]
        result[name] = (kind, flags, addr, size, align, hashlib.sha256(blob).hexdigest())
    if not result.get(b".text") or not result[b".text"][3]:
        raise ValueError(path)
    print(path.name, hashlib.sha256(data).hexdigest(), len(result), result[b".text"][-1])
    return entry, result


for profile in ("photo-decodeurs", "live-admission-a8"):
    file = Path(sys.argv[1]) / profile
    if sections(file) != sections(file.with_suffix(".stripped")):
        raise ValueError(profile)
