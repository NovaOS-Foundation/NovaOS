# SPDX-License-Identifier: MIT
"""Relais EFI réseau privé. Q35, un démarrage par image et aucun contrôleur externe."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import secrets
import shutil
import struct
import subprocess as sp
import sys
from types import SimpleNamespace

from lire_enfant_efi import CAS, MODES, relire, selection
from lire_remise_invitee import exiger


def construire(nova, cible):
    build = runpy.run_path(str(nova / "tests/efi_cooperation/construire.py"))
    image = build["image"]
    exiger("OS-build" in cible.parts and cible.parent == nova.parent.parent and
           not cible.exists() and shutil.disk_usage(cible.parent).free >= 42 << 30,
           "Emplacement ou réserve")
    exiger(not any(k in os.environ for k in ("CARGO_ENCODED_RUSTFLAGS", "RUSTFLAGS")), "Options")
    cible.mkdir(mode=0o700)
    triple = "x86_64-unknown-uefi"
    env = dict(os.environ, CARGO_TARGET_DIR=str(cible / "cargo"), CARGO_INCREMENTAL="0",
               RUSTFLAGS=" ".join(["--remap-path-prefix=" + str(nova.parent) + "=/src",
                                   "--remap-path-prefix=" + str(Path.home()) + "=/home",
                                   "-C", "link-arg=/timestamp:0", "-C", "link-arg=/debug:none"]))
    sp.run(["cargo", "rustc", "--release", "--offline", "--locked", "--target", triple,
            "--bin", "amont", "--features", "amont-efi-ram"],
           cwd=nova / "tests/efi_cooperation", env=env, check=True)
    pe = (cible / "cargo" / triple / "release/amont.efi").read_bytes()
    image.verifier_pe(pe)
    (cible / "BOOTX64.EFI").write_bytes(pe)
    (cible / "tiers").write_bytes(build["licences"]())
    print(image.sha(pe))


def repere(cas, faits, *, froid=False):
    choix = CAS
    if froid:
        from lire_froid_invite import CAS as choix
    exiger(cas in choix and cas not in faits, "Variante inconnue ou réutilisée")
    mode, famille = cas[6:].rsplit("-", 1)
    if froid:
        # Les perturbations du superviseur restent étrangères au PE v3.
        mode = "ok"
    defi = secrets.token_bytes(16)
    generation = secrets.randbits(64)
    exiger(defi != bytes(16) and generation and
           all(defi != d and generation != g for d, g in faits.values()), "Lancement ambigu")
    suite = struct.pack("<QBB6x", generation, 2 if famille == "alx" else 1, MODES.index(mode))
    # Contre-épreuve. Seul le fichier lu par le PE porte le défi d'une
    # autre entrée. Les deux pages sont alors cohérentes entre elles.
    entree = defi
    if mode == "autre":
        ancien = "amont-ok-" + famille
        exiger(ancien in faits, "Le lancement de référence doit précéder le test étranger")
        entree = faits[ancien][0]
    faits[cas] = (defi, generation)
    return generation, defi + suite, entree + suite


def demande_dxe(ligne, entree, *, ouvertures=False, agents=False):
    # Les scénarios v4 et v5 utilisent le même repère dans le fichier et la demande.
    # Aucune conversion silencieuse d'une entrée ancienne ou déjà préparée.
    exiger(len(ligne) == 32 and ligne == entree and ligne[26:] == bytes(6),
           "Entrée du témoin DXE")
    exiger(not agents or (ouvertures and ligne[25] == 0), "Demande du profil agents")
    usage = b"AGT001" if agents else b"OUV001" if ouvertures else b"DXE001"
    return ligne[:26] + usage, entree[:26] + usage


def produits_v2(noyau, relais):
    # Refus avant création des supports si un des exécutables est celui
    # de l'ancien banc. Le contenu de la pièce reste vérifié dans l'invité.
    exiger(b"AMONT bsp " in noyau and b"NVS bsp " in noyau
           and b"NVS limine " in noyau and b"OEM armement" not in noyau, "Noyau NVS")
    exiger(b"NVS amont lecture=" in relais, "Émetteur NVS")


def produits_v3(noyau, relais):
    produits_v2(noyau, relais)
    exiger(b"ENFANT avant " in noyau and b"ENFANT fin " in noyau, "Noyau enfant")
    exiger(b"ENFANT efi " in relais, "Émetteur enfant")


def preparer(q, memoire, *, dxe=False, ouvertures=False, agents=False, froid=False):
    exiger(not froid or not (dxe or ouvertures or agents), "Froid avec inventaire DXE")
    exiger(ouvertures or not agents, "Agents sans ouvertures")
    exiger(dxe or not ouvertures, "Ouvertures sans constat DXE")
    f = q.f
    racine = f.BASE / "amont-efi"
    pe = racine / "BOOTX64.EFI"
    chargeur = f.R / "limine"
    elf = f.BASE / "iso-x86_64-unknown-none/novaos"
    acteur = elf.with_name("acteur.elf")
    recu = f.NOVA.parent / "components/.novacoreutils.json"
    exiger(elf.read_bytes().count(acteur.read_bytes()) == 1, "Acteur embarqué")
    produits_v3(elf.read_bytes(), pe.read_bytes())
    exiger((b"FROID domaine " in elf.read_bytes()) == froid, "Profil de remise")
    support = runpy.run_path(str(f.NOVA / "tests/efi_cooperation/retrait.py"))["support"]
    faits = {}

    def image(b, dossier, *, oem):
        generation, ligne, entree = repere(oem, faits, froid=froid)
        if dxe:
            ligne, entree = demande_dxe(ligne, entree, ouvertures=ouvertures, agents=agents)
        stage = dossier / "stage"
        stage.mkdir(mode=0o700)
        noyau = stage / "NOVAOS.ELF"
        sp.run(["llvm-objcopy", "--strip-all", elf, noyau], check=True)
        cmdline = "ethernet-oem-ram-" + oem + ":" + ligne.hex()
        conf = ("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n"
                "hash_mismatch_panic: yes\n/NovaOS EFI amont\n    protocol: limine\n"
                "    path: boot():/NOVAOS.ELF#" + hashlib.blake2b(noyau.read_bytes()).hexdigest()
                + "\n    cmdline: " + cmdline + "\n").encode()
        (stage / "limine.conf").write_bytes(conf)
        boot = stage / "LIMINE.EFI"
        shutil.copyfile(chargeur / "bin/BOOTX64.EFI", boot)
        sp.run([chargeur / "bin/limine", "enroll-config", boot, hashlib.blake2b(conf).hexdigest()],
               check=True)
        b.notices(stage / "TIERS.TXT", chargeur, dict(os.environ, TMPDIR=str(dossier),
                  CARGO_TARGET_DIR=str(f.BASE / "iso-cargo")))
        legal = (racine / "tiers").read_bytes() + (stage / "TIERS.TXT").read_bytes()
        digest = support(dossier / "demarrage.img", pe.read_bytes(), noyau.read_bytes(),
                         boot.read_bytes(), conf, legal, amont=entree)
        preuves = {p.name: q.empreinte(p.read_bytes()) for p in (elf, acteur, noyau, pe, boot, recu)}
        preuves.update(image=digest, revision=json.loads(recu.read_text())["novaOS"],
                       generation=generation, memoire_mio=memoire, config=q.empreinte(conf),
                       fichier_efi=q.empreinte(entree), format_nvs=3)
        if froid:
            preuves.update(profil="froid")
        if dxe:
            preuves.update(format_nvs=4, usage_dxe="DXE001")
            if ouvertures:
                preuves.update(format_nvs=5, usage_ouvertures="OUV001")
                if agents:
                    preuves.update(format_nvs=6, usage_dxe="NICDX001",
                                   usage_ouvertures="NICOUV01", usage_agents="AGT001")
        (dossier / "entrees.json").write_text(json.dumps(preuves, indent=2) + "\n")
        return digest
    return SimpleNamespace(f=f, image=image, original_inactif=q.original_inactif)

def main(args):
    os.umask(0o077)
    if len(args) == 2 and args[0] == "relire":
        serie = Path(args[1])
        d = json.loads(serie.with_name("entrees.json").read_bytes())
        exiger(d["format_nvs"] == 3, "Version de remise NVS")
        print(json.dumps(relire(serie.read_text(errors="replace"), serie.parent.name,
                                d["memoire_mio"], d["generation"])))
        return
    sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
    import isolation_q35 as q
    import oem_q35
    lecteur = Path(__file__).resolve()
    if args == ["construire"]:
        construire(q.f.NOVA, q.f.BASE / "amont-efi")
    elif len(args) > 2 and args[0] == "campagne" and args[1] in ("384", "4096"):
        oem_q35.campagne(preparer(q, int(args[1])), selection(args[2:]), str(lecteur))
    elif len(args) == 4 and args[0] == "boot" and args[1] in CAS:
        dst = q.f.R / args[1]
        d = json.loads((dst / "entrees.json").read_bytes())
        exiger(d["format_nvs"] == 3 and d["image"] == args[3]
               and d["memoire_mio"] in (384,4096), "Paramètres Q35")
        q.demarrer(q.f.charger(False), dst, args[3], args[2], lecteur=lecteur,
                   grand=d["memoire_mio"] == 4096, relais_efi=True)
    else:
        raise SystemExit("construire | campagne 384|4096 cas... | relire série")


if __name__ == "__main__":
    main(sys.argv[1:])
