# SPDX-License-Identifier: MIT
"""Phase 1 NVMe, CD en lecture seule et copie inactive du banc Foundation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

import foundation_q35 as f
from mesure_foundation import empreinte, exiger, original_inactif

COEX = sys.argv[1:2] in (["preparer-coexistence"], ["campagne-coexistence"], ["boot-coexistence"])
# Sous-ensemble de la recette READ pour l'attribution. Même profil noyau
# et même préparation. Aucun cas d'écriture ou de reprise supplémentaire.
ATTRIBUTION = sys.argv[1:2] in (["preparer-attribution"], ["campagne-attribution"])
CAS = (("lecture", "retrait") if ATTRIBUTION else
       ("lecture", "retrait", "client", "absent") + (("pertes",) if COEX else ()))
CIBLE = f.BASE / "OS-build/cargo/x86_64-unknown-none/release"


def digest(p):
    return empreinte(p.read_bytes())


def cd(cas):
    if COEX and cas == "pertes":
        return f.R / "pertes/lecture.iso"
    return f.R / (("lecture" if cas == "absent" else cas) + ".iso")


def esp(destination, pe):
    from support_a8 import fat_files, notices
    from support import PART, S, volume
    blocs, _ = volume(0, "NOVAOS", pe)
    with destination.open("xb") as fichier:
        fichier.truncate(PART*S)
        for secteur, data in blocs.items():
            exiger(0 <= secteur*S < PART*S and secteur*S+len(data) <= PART*S, "Étendue FAT")
            fichier.seek(secteur*S)
            fichier.write(data)
    attendu = {"EFI/BOOT/BOOTX64.EFI": pe, "LICENCES.TXT": notices()}
    exiger(fat_files(destination.read_bytes(), (0, PART*S), "NOVAOS") == attendu, "Relecture ESP")


def preparer():
    b = f.charger(True)
    importer()
    elf = CIBLE / "novaos"
    recu = f.NOVA.parent / "components/.novacoreutils.json"
    preuves = dict(noyau=digest(elf), recu=digest(recu), revision=json.loads(recu.read_bytes())["novaOS"])
    chargeur = f.R / "limine"
    noyau = f.R / "novaos.elf"
    sp.run(["llvm-objcopy", "--strip-all", elf, noyau], check=True)
    brut = noyau.read_bytes()
    exiger(brut[18:20] == b"\x3e\x00", "Architecture du noyau")
    preuves["charge"] = empreinte(brut)
    preuves["acteurs"] = acteurs(brut)
    b.notices(f.R / "TIERS.TXT", chargeur, dict(os.environ))
    for nom in CAS:
        dst = f.R / nom
        dst.mkdir(mode=0o700)
        if nom == "absent":
            continue
        stage = dst / "cd"
        (stage / "boot").mkdir(parents=True)
        shutil.copyfile(noyau, stage / "boot/novaos.elf")
        shutil.copyfile(f.R / "TIERS.TXT", stage / "TIERS.TXT")
        conf = ("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n"
                "hash_mismatch_panic: yes\n/NovaOS NVMe\n    protocol: limine\n"
                "    path: boot():/boot/novaos.elf#" + hashlib.blake2b(brut).hexdigest()
                + "\n    cmdline: nvme-" + ("lecture-pertes" if nom == "pertes" else nom) + "\n").encode()
        (stage / "limine.conf").write_bytes(conf)
        boot = dst / "BOOTX64.EFI"
        shutil.copyfile(chargeur / "bin/BOOTX64.EFI", boot)
        sp.run([chargeur / "bin/limine", "enroll-config", boot, hashlib.blake2b(conf).hexdigest()], check=True)
        esp(stage / "boot/esp.bin", boot.read_bytes())
        exiger(not cd(nom).exists(), "CD déjà présent")
        sp.run(["xorriso", "-as", "mkisofs", "-R", "-J", "-V", "NOVAOS", "-e", "boot/esp.bin",
                "-no-emul-boot", "-efi-boot-part", "--efi-boot-image", "--protective-msdos-label",
                "-o", cd(nom), "."], cwd=stage, check=True)
        for p in ("boot/novaos.elf", "boot/esp.bin", "limine.conf", "TIERS.TXT"):
            exiger(sp.check_output(["/usr/bin/tar", "-xOf", cd(nom), p]) == (stage / p).read_bytes(),
                   "Relecture du CD " + p)
        preuves[nom] = dict(iso=digest(cd(nom)), boot=digest(boot), conf=empreinte(conf))
    (f.R / "entrees.json").write_text(json.dumps(preuves, indent=2) + "\n")
    verifier_acteurs(json.loads((f.R / "entrees.json").read_bytes()))


def acteurs(brut):
    fichiers = {}
    for nom in ("driver", "block", "client", "manager") + (("titulaire",) if COEX else ()):
        p, = CIBLE.glob("build/novaos-*/out/nvme_" + nom + ".bin")
        exiger(p.stat().st_size and brut.count(p.read_bytes()) == 1, "Acteur absent ou répété")
        fichiers[nom] = digest(p)
    return fichiers


def verifier_acteurs(entrees):
    # Le scénario « client » et le binaire du même nom doivent tous deux
    # rester identifiables après sérialisation des trois CD.
    brut = (f.R / "novaos.elf").read_bytes()
    exiger(empreinte(brut) == entrees["charge"], "Noyau chargé")
    exiger(entrees.get("acteurs") == acteurs(brut), "Inventaire des acteurs incomplet")
    if ATTRIBUTION:
        exiger(set(entrees) == {"lecture", "retrait", "acteurs", "recu", "charge",
                               "revision", "noyau"} and all("iso" in entrees[n] for n in CAS),
               "Sélection READ attribution")
    else:
        exiger("iso" in entrees["client"], "CD client incomplet")


def importer():
    sys.path.insert(0, str(f.NOVA / "tests"))
    import nvme_qemu
    exiger(Path(nvme_qemu.__file__) == f.NOVA / "tests/nvme_qemu.py", "Recette NVMe")
    return nvme_qemu


def verifier_originaux(b):
    exiger(digest(b.FW) == b.FW_SHA and empreinte(original_inactif()["inactif"]) == b.OFF,
           "Originaux du banc")
    return dict(code=b.FW_SHA, magasin=b.OFF)


def demarrer(nom, precedent, sha):
    exiger(nom in CAS, "Profil de lecture")
    b = f.charger(False)
    from confinement_local import restreindre
    recette = importer()
    journal, verrou, originaux = {}, {}, {}
    dst = f.R / nom
    try:
        with b.qualification(f.PARTAGE, verrou, action="NVMe phase 1 sans réseau"):
            restreindre()
            originaux["avant"] = verifier_originaux(b)
            initial = b.records(original_inactif()["inactif"])
            db, = (b.h(v[1]) for k, v in initial.items() if k[0] == "db")

            def inspecter(p):
                brut = p.read_bytes()
                etat = b.records(brut)
                bases = b.comparer_bases(initial, etat, db)
                exiger(etat.get(b.regression.LIMINE) == initial.get(b.regression.LIMINE), "Chargeur")
                return dict(fichier=b.h(brut), bases=bases,
                            exceptions=b.verifier_journal(brut, bases, b.regression.LIMINE))

            exiger(cd(nom).resolve(strict=True) == cd(nom) and digest(cd(nom)) == sha, "CD du démarrage")
            b.verifier_accord("initialisation-ovmf-a8", f.BANQUE, fichier=precedent,
                              firmware=b.FW_SHA, image=sha, essai=str(dst))
            try:
                with b.utilisation(f.BANQUE, journal, attendu=precedent, inscriptible=True,
                                   verifier_politique=inspecter) as banque:
                    owner = f.PARTAGE / ".qualification-utilitaires-exclusive.lock/owner.json"
                    exiger(json.loads(owner.read_text())["pid"] == os.getpid(), "Verrou")
                    ligne = recette.run("lecture" if nom == "pertes" else nom, 2, 512, cd(nom), (b.FW, f.BANQUE), dst, banque=banque)
                    exiger(ligne["sha256_iso"] == sha, "CD différent")
            finally:
                originaux["apres"] = verifier_originaux(b)
    finally:
        compte = dict(ovmf=journal, originaux=originaux, verrou_libere="liberation" in verrou)
        fichier = "controle.json" if "avant" in journal else "interruption.json"
        (dst / fichier).write_text(json.dumps(compte, indent=2) + "\n")


def campagne():
    b = f.charger(False)
    from mmio import accord
    entrees = json.loads((f.R / "entrees.json").read_bytes())
    exiger(digest(CIBLE / "novaos") == entrees["noyau"]
           and digest(f.NOVA.parent / "components/.novacoreutils.json") == entrees["recu"],
           "Assemblage ou noyau différent")
    verifier_acteurs(entrees)
    images = {nom: digest(cd(nom)) for nom in CAS}
    for nom, sha in images.items():
        exiger(sha == entrees["pertes" if nom == "pertes" else cd(nom).stem]["iso"] and not (f.R / nom / "controle.json").exists(),
               "Sélection ou réemploi du CD")
    precedent = b.OFF
    verifier_originaux(b)
    f.creer(b, images["lecture"])
    try:
        for nom, sha in images.items():
            dst = f.R / nom
            accord(f.R, "initialisation-ovmf-a8", fichier=precedent,
                   firmware=b.FW_SHA, image=sha, essai=str(dst))
            sp.run([sys.executable, "-B", __file__, "boot-coexistence" if COEX else "boot", nom, precedent, sha], check=True)
            j = json.loads((dst / "controle.json").read_bytes())
            avant, apres = (j["ovmf"][k] for k in ("avant", "apres"))
            exiger(j["verrou_libere"] and avant["fichier"] == precedent
                   and avant["bases"] == apres["bases"]
                   and j["originaux"]["avant"] == j["originaux"]["apres"], "Continuité du magasin")
            precedent = apres["fichier"]
            print(nom, "contrôlé", flush=True)
    finally:
        b.retirer(f.R)
        exiger(not f.BANQUE.exists(), "Retrait du magasin")
        verifier_originaux(b)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] in (["preparer"], ["preparer-coexistence"], ["preparer-attribution"]):
        preparer()
    elif sys.argv[1:] in (["campagne"], ["campagne-coexistence"], ["campagne-attribution"]):
        campagne()
    elif len(sys.argv) == 5 and sys.argv[1] in ("boot", "boot-coexistence"):
        demarrer(*sys.argv[2:])
    else:
        sys.exit("preparer | campagne")
