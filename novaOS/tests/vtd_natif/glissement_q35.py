# SPDX-License-Identifier: MIT
"""Adresses KASLR pour les observateurs Q35 écrits avec les adresses de liaison.

La VM est arrêtée à l'entrée d'ExitBootServices : le chargeur a déjà relogé le noyau
et n'y a pas encore sauté. Le glissement est lu dans la mémoire physique et n'est admis
que si chaque relocation R_X86_64_RELATIVE de l'ELF donne la même valeur, dans une seule
image. Aucune écriture dans l'invité, aucune protection retirée.
"""
import json
from pathlib import Path
import re
import struct
import time
import zlib

RAM = 384 << 20
EBS = 232  # EFI_BOOT_SERVICES.ExitBootServices
MASQUE = (1 << 64) - 1


def exiger(ok, motif):
    if not ok:
        raise ValueError(motif)


def segments(elf):
    b = Path(elf).read_bytes()
    exiger(b[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", b, 16)[0] == 3, "ELF relogeable")
    off, = struct.unpack_from("<Q", b, 32)
    taille, nombre = struct.unpack_from("<HH", b, 54)
    charges, dyn = [], None
    for i in range(nombre):
        t, drapeaux, o, va, _pa, fs, ms, _al = struct.unpack_from("<IIQQQQQQ", b, off + i * taille)
        if t == 1:
            charges.append((va, o, fs, ms, drapeaux))
        elif t == 2:
            dyn = b[o:o + fs]
    champs = dict(struct.iter_unpack("<QQ", dyn))
    def fichier(va):
        s, = [s for s in charges if s[0] <= va < s[0] + s[2]]
        return s[1] + va - s[0]
    exiger(champs[9] == 24, "Relocations RELA")
    debut = fichier(champs[7])
    relocs = []
    for r, info, addend in struct.iter_unpack("<QQQ", b[debut:debut + champs[8]]):
        exiger(info == 8, "Relocation autre que RELATIVE")
        relocs.append((r, addend))
    exiger(relocs, "Aucune relocation")
    return b, charges, relocs, struct.unpack_from("<Q", b, 24)[0]


def memoire(q, run):
    p = Path(run) / "ram-glissement.tmp"
    exiger(not p.exists(), "Tampon occupé")
    try:
        q.call("pmemsave", val=0, size=RAM, filename=str(p))
        return p.read_bytes()
    finally:
        p.unlink(missing_ok=True)


def services(ram):
    """Tables EFI_BOOT_SERVICES dont le CRC est exact. Rend les entrées ExitBootServices."""
    trouves = set()
    for m in re.finditer(b"BOOTSERV", ram):
        i = m.start()
        taille, crc = struct.unpack_from("<II", ram, i + 12)
        if i % 8 or not 240 <= taille <= 1024 or i + taille > len(ram):
            continue
        table = bytearray(ram[i:i + taille])
        table[16:20] = bytes(4)
        if zlib.crc32(table) == crc:
            trouves.add(struct.unpack_from("<Q", table, EBS)[0])
    return trouves


def glissement(ram, elf):
    b, charges, relocs, entree = segments(elf)
    base = min(s[0] for s in charges)
    texte, = [s for s in charges if s[0] <= entree < s[0] + s[2]]
    exiger(texte[4] == 5, "Segment d'entrée exécutable")
    # Page de code repère sans relocation. Hors des emplacements relogés, tout le code doit être identique.
    va, o, fs = texte[:3]
    slots = [r - va for r, _ in relocs if va <= r < va + fs]
    libres = [i for i in range(0, fs - 4096, 4096) if not any(i - 8 < r < i + 4096 for r in slots)]
    exiger(libres, "Aucune page repère")
    def neutre(code):
        code = bytearray(code)
        for r in slots:
            code[r:r + 8] = bytes(8)
        return code
    attendu = neutre(b[o:o + fs])
    repere = b[o + libres[0]:o + libres[0] + 4096]
    valides = []
    for m in re.finditer(re.escape(repere), ram):
        debut = m.start() - libres[0]
        phys = debut - (va - base)
        if m.start() % 4096 or phys < 0 or neutre(ram[debut:debut + fs]) != attendu:
            continue
        ecarts = {(struct.unpack_from("<Q", ram, phys + r - base)[0] - a) & MASQUE for r, a in relocs}
        if len(ecarts) == 1:
            valides.append((phys, ecarts.pop()))
    exiger(len(valides) == 1, f"Noyau relogé absent ou ambigu ({len(valides)})")
    phys, ecart = valides[0]
    exiger(ecart and not ecart % 4096 and (base + ecart) & MASQUE >= 0xffffffff80000000, "KASLR sans glissement")
    return phys, ecart, len(relocs), base, max(s[0] + s[3] for s in charges)


def classe(debug, qmp, elf, run):
    """Même classe GDB, avec traduction des adresses de liaison du noyau."""
    class Glisse(debug):
        ecart = None

        def __init__(self):
            super().__init__()
            q = qmp()
            essais = 0
            while True:
                self._courir(.1)
                essais += 1
                entrees = services(memoire(q, run))
                if entrees:
                    break
                exiger(essais < 200, "Services EFI absents")
            for a in entrees:
                super().watch(a)
            super().resume()
            pc = super().pc()
            exiger(pc in entrees, "Arrêt hors ExitBootServices")
            phys, self.ecart, n, self.base, self.fin = glissement(memoire(q, run), elf)
            for a in entrees:
                super().remove(a)
            with (Path(run) / "kaslr.json").open("x") as f:
                json.dump(dict(glissement=hex(self.ecart), base_physique=hex(phys), relocations_verifiees=n,
                               arret="ExitBootServices", sondages=essais), f, indent=2)
                f.write("\n")

        def _courir(self, duree):
            # « c » puis interruption GDB. La réponse d'arrêt suit l'octet 0x03.
            self.sock.sendall(b"$c#63")
            exiger(self.sock.recv(1) == b"+", "Acquittement GDB")
            time.sleep(duree)
            self.sock.sendall(b"\x03")
            exiger(self.sock.recv(1) == b"$", "Paquet GDB")
            charge = bytearray()
            while (c := self.sock.recv(1)) != b"#":
                exiger(c, "GDB fermé")
                charge += c
            somme = self.sock.recv(1) + self.sock.recv(1)
            exiger(int(somme, 16) == sum(charge) & 255 and charge[:1] in (b"T", b"S"), "Arrêt GDB")
            self.sock.sendall(b"+")

        def command(self, txt):
            m = re.fullmatch(r"(m|[Zz]1,)([0-9a-f]+)(,.*)", txt)
            if m and self.ecart is not None and self.base <= int(m[2], 16) < self.fin:
                txt = f"{m[1]}{(int(m[2], 16) + self.ecart) & MASQUE:x}{m[3]}"
            return super().command(txt)

        def pc(self):
            v = super().pc()
            if self.ecart is None:
                return v
            lien = (v - self.ecart) & MASQUE
            return lien if self.base <= lien < self.fin else v
    return Glisse
