# SPDX-License-Identifier: MIT
"""Relire les tables privées sans extraction. Ne diffuser ni tables ni sommes OEM."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import zipfile


def table(path):
    with zipfile.ZipFile(path) as z:
        names = {"ACPI/DMAR.bin", "ACPI/APIC.bin", "ACPI/MCFG.bin", "ACPI/HPET.bin",
                 "inventaire.json", "rapport.txt"}
        if (len(z.namelist()) != 7 or set(z.namelist()) != names | {"SHA256SUMS"}
                or z.testzip() is not None):
            raise ValueError("Archive inattendue")
        for line in z.read("SHA256SUMS").decode("utf-8-sig").splitlines():
            digest, name = line.split()
            if name not in names or hashlib.sha256(z.read(name)).hexdigest() != digest.lower():
                raise ValueError("Manifeste incohérent")
            names.remove(name)
        if names:
            raise ValueError("Manifeste incomplet")
        raw = z.read("ACPI/DMAR.bin")
        if (not 48 <= len(raw) <= 16384 or raw[:4] != b"DMAR"
                or int.from_bytes(raw[4:8], "little") != len(raw) or sum(raw) % 256):
            raise ValueError("DMAR")
        print(path.stem, hashlib.sha256(path.read_bytes()).hexdigest(),
              hashlib.sha256(raw).hexdigest(), flush=True)
        return struct.pack("<I", len(raw)) + raw


def main():
    directory, hosts = map(Path, sys.argv[1:])
    payload = b"".join(table(directory / (p + ".zip"))
                       for p in ("msi-ge62-6qc", "dynabook-tecra-a50-j"))
    case = "fin_bail::partage::production::declarations_privees"
    for arch, isa in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        result = subprocess.run(["/usr/bin/arch", isa, hosts / arch / "validation",
                                 "--ignored", "--exact", case, "--nocapture"],
                                input=payload, stdout=subprocess.PIPE, check=True)
        log = result.stdout.decode()
        if ("1 passed; 0 failed" not in log or log.count("DMAR privee conforme ") != 2):
            raise ValueError("Relecture non exécutée")
        print(arch, log)


if __name__ == "__main__":
    main()
