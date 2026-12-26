#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Session nsh d'un PC sous QEMU : écran relu trame par trame, clavier simulé.

Usage : session_pc.py ISO_OU_IMAGE DOSSIER_NEUF [clavier-usb]

L'ISO vient de `scripts/iso.sh` sans scénario, l'image de `boot/novalogs/cle.py`.
Aucun disque n'est fourni : NovaOS n'a que son disque en mémoire. OVMF_CODE et
OVMF_VARS désignent les magasins du micrologiciel.
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

TRAMES = (Path(__file__).resolve().parents[1] / "kernel/src/hardware/framebuffer/spleen-8x16.bin").read_bytes()
SIGNES = [chr(c) for c in (*range(32, 127), *range(160, 256))] + list("ŒœŸ€")
LUS = {}
for i, signe in enumerate(SIGNES):
    LUS.setdefault(TRAMES[16 * i:16 * i + 16], signe)
FOND = bytes((5, 12, 22))

# Position des touches d'un clavier AZERTY, sous leurs noms QEMU.
TOUCHES = {c: (c,) for c in "bcdefghijklnoprstuvxy"}
TOUCHES |= {"a": ("q",), "q": ("a",), "z": ("w",), "w": ("z",), "m": ("semicolon",), " ": ("spc",), "\n": ("ret",), "\x1b": ("esc",),
            ",": ("m",), ";": ("comma",), ":": ("dot",), "!": ("slash",), ".": ("shift", "comma"), "/": ("shift", "dot"),
            "|": ("alt_r", "6")}
TOUCHES |= {c: (k,) for c, k in zip("&é\"'(-è_çà", "1234567890")} | {k: ("shift", k) for k in "1234567890"}


class Echec(Exception):
    pass


class PC:
    def __init__(self, support, dossier, usb):
        dossier.mkdir()
        self.d = dossier
        # Le clavier USB de QEMU rend un changement par lecture et perd les suivants.
        self.pas = 0.12 if usb else 0.05
        qmp, magasin = dossier / "qmp", dossier / "vars.fd"
        magasin.write_bytes(Path(os.environ["OVMF_VARS"]).read_bytes())
        c = ["qemu-system-x86_64", "-machine", "q35,kernel-irqchip=split", "-cpu", "max", "-smp", "4", "-m", "512M", "-nodefaults",
             "-no-reboot", "-display", "none", "-vga", "std", "-net", "none",
             "-device", "intel-iommu,intremap=on,eim=off,aw-bits=48,caching-mode=on,device-iotlb=off",
             "-drive", f"if=pflash,format=raw,readonly=on,file={os.environ['OVMF_CODE']}", "-drive", f"if=pflash,format=raw,file={magasin}",
             "-serial", f"file:{dossier / 'com1'}", "-qmp", f"unix:{qmp},server=on,wait=off", "-device", "qemu-xhci,id=xhci"]
        if usb:
            c += ["-device", "usb-kbd,bus=xhci.0"]
        if support.suffix == ".img":
            c += ["-drive", f"if=none,id=cle,format=raw,snapshot=on,file={support}", "-device", "usb-storage,drive=cle,bootindex=1,bus=xhci.0"]
        else:
            c += ["-cdrom", str(support)]
        self.p = subprocess.Popen(c, stderr=open(dossier / "qemu.out", "wb"))
        for _ in range(100):
            self.s = socket.socket(socket.AF_UNIX)
            try:
                self.s.connect(str(qmp))
                break
            except OSError:
                time.sleep(0.1)
        self.f = self.s.makefile("rw")
        self.f.readline()
        self.qmp("qmp_capabilities")

    def qmp(self, ordre, **arguments):
        self.f.write(json.dumps({"execute": ordre, "arguments": arguments}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "return" in r:
                return r["return"]
            if "error" in r:
                raise Echec(r["error"])

    def touche(self, *noms):
        self.qmp("send-key", keys=[{"type": "qcode", "data": n} for n in noms], **{"hold-time": 15})
        time.sleep(self.pas)

    def taper(self, texte):
        for c in texte:
            self.touche(*TOUCHES[c])

    def ecran(self):
        photo = self.d / "ecran.ppm"
        self.qmp("screendump", filename=str(photo))
        b = photo.read_bytes()
        m = re.match(rb"P6\n(\d+) (\d+)\n255\n", b)
        w, h, pixels = int(m[1]), int(m[2]), b[m.end():]

        def case(x, y):
            trame = bytearray()
            for j in range(16):
                o = ((y + j) * w + x) * 3
                trame.append(sum((pixels[o + 3 * i:o + 3 * i + 3] != FOND) << 7 - i for i in range(8)))
            # Le curseur souligne le bas de sa case : seul, il se lit « _ ».
            sans = bytes(trame[:15]) + b"\0"
            return LUS.get(bytes(trame)) or (LUS.get(sans, "\ufffd") if any(sans) else "_")
        return "\n".join("".join(case(x, y) for x in range(9, w - 17, 9)).rstrip() for y in range(0, h - 17, 18))

    def attendre(self, motif, delai=20):
        fin = time.monotonic() + delai
        while time.monotonic() < fin and self.p.poll() is None:
            if m := re.search(motif, e := self.ecran(), re.M):
                return m
            time.sleep(0.1)
        raise Echec(f"absent de l'écran : {motif}\n{e}")

    def commande(self, ligne, motif=""):
        """Écran effacé, ligne tapée, réponse exacte entre les deux invites."""
        self.taper("clear\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(ligne + "\n")
        return self.attendre(rf"^nsh> {re.escape(ligne)}\n{motif}^nsh> _?\s*\Z")

    def arreter(self):
        self.qmp("quit")
        self.p.wait(10)


def essai(m, usb):
    if usb:
        for n, chiffre in enumerate(m.attendre(r"clavier USB : (\d{6})", 60)[1]):
            m.attendre(rf"\({n}/6 reçus\)")
            m.taper(chiffre)
        m.attendre("Clavier USB accepté")
        m.touche("shift")  # QEMU oublie le relâchement en cours quand le clavier est repris.
    m.attendre(r"^nsh> _", 60)
    m.commande("echo é à ç", "é à ç\n")
    m.commande("ls", "bienvenue.txt\ndocuments\n")
    m.commande("cat documents/poeme.txt", r"Le ciel est.*\n(.*\n)+Paul Verlaine, Sagesse\n")
    m.commande("wc documents/poeme.txt", "6 22 123 documents/poeme.txt\n")
    m.commande("cat documents/poeme.txt | wc -l", "6\n")
    m.commande("head -n 2 documents/nombres.txt", "Ligne 1\nLigne 2\n")
    m.commande("tail -n 2 documents/nombres.txt", "Ligne 199\nLigne 200\n")
    m.commande("cp bienvenue.txt copie.txt")
    m.commande("mkdir d")
    m.commande("mv copie.txt d/b.txt")
    m.commande("ls d", "b.txt\n")
    m.commande("rm d/b.txt")
    m.commande("rmdir d")
    m.commande("cat absent", "introuvable\nstatut 20\n")
    # Défilement complet.
    m.taper("cat documents/nombres.txt\n")
    m.attendre(r"^Ligne 199\nLigne 200\nnsh> _")
    # more : page suivante, puis q rend l'invite.
    m.taper("more documents/nombres.txt\n")
    m.attendre(r"^Ligne 1\nLigne 2\n")
    m.attendre(r"^--More--")
    m.taper(" ")
    m.attendre(r"^--More--\nLigne 2\d\n(.*\n)+--More--")
    m.taper("q")
    m.attendre(r"^--More--\nnsh> _")
    # vi : écrire, se déplacer aux flèches, enregistrer.
    m.taper("vi essai.txt\n")
    m.attendre(r"vi \[NORMAL\] essai.txt \[nouveau\]")
    m.taper("ibonjour\nmonde\x1b")
    m.attendre(r"^bonjour\nmonde")
    m.touche("up")
    m.attendre(r"\[modifié\] 1:")
    m.taper(":wq\n")
    m.commande("cat essai.txt", "bonjour\nmonde\n")
    # Édition de la ligne : flèches, début, fin, suppression, historique.
    m.taper("clear\n")
    m.attendre(r"^nsh> _?\s*\Z")
    m.taper("xcho ok")
    m.touche("home")
    m.touche("delete")
    m.taper("e")
    m.touche("end")
    m.taper("a\n")
    m.attendre(r"^nsh> echo oka\noka\nnsh> _")
    m.touche("up")
    m.attendre(r"^nsh> echo oka_?\s*\Z")
    m.taper("\n")
    # Sessions suivantes : mêmes fichiers, aucune page perdue.
    for n in range(4):
        m.taper("exit\n")
        m.attendre(r"Nouvelle session\.\nnsh> _")
        m.commande("cat essai.txt", "bonjour\nmonde\n")
    journal = (m.d / "com1").read_text(errors="replace")
    libres = [int(x) for x in re.findall(r"phase=services_admis .* libres=(\d+)", journal)]
    # Relevé pendant le lancement : quelques pages varient, sans jamais s'accumuler.
    if len(libres) != 5 or max(libres) - min(libres) > 16:
        raise Echec(f"pages libres par session : {libres}")
    if journal.count("SESSION fin ok=true servie=true") != 4 or "Panique" in journal:
        raise Echec("fin de session")
    return libres


def main():
    if len(sys.argv) not in (3, 4) or sys.argv[3:] not in ([], ["clavier-usb"]):
        sys.exit(__doc__)
    m = PC(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), len(sys.argv) == 4)
    try:
        print("OK, pages libres par session :", essai(m, len(sys.argv) == 4))
    except Echec as e:
        sys.exit(f"ECHEC {e}")
    finally:
        m.arreter()


if __name__ == "__main__":
    main()
