# SPDX-License-Identifier: MIT
"""Une exécution EL0 sur ArmVirt/GICv2, sans carte réseau, magasin inactif."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

from isolation_q35 import relire
from mesure_foundation import BASE, NOVA, PARTAGE, empreinte, exiger

PREP = NOVA / "boot/preparation-a8"
sys.path.insert(0, str(PREP))
from regression_arm import BASES, LIMINE, live, records, utilisation, verifier_journal

D = BASE / "OS-build/iso-arm"
FW = Path("/opt/homebrew/share/qemu/edk2-aarch64-code.fd")
ORIGINAL = FW.with_name("edk2-arm-vars.fd")
ATTENDUS = ("47765fe344818cbc464b1c14ae658fb4b854f5c2ceffa982411731eb4865594d",
            "b3b855c5a80310168051164986855692d1bdb06e67619856177965cd87c6774f")


def digest(p):
    return empreinte(p.read_bytes())


def esp(cd):
    # Même constructeur FAT32 que Q35. Changer uniquement le nom court du
    # chargeur dans la nouvelle entrée de répertoire, puis relire les deux FAT.
    from support_a8 import fat_files, notices
    from support import DATA, PART, S, volume
    pe = (cd/"EFI/BOOT/BOOTAA64.EFI").read_bytes()
    blocs, _ = volume(0, "NOVAOS", pe)
    entree = bytearray(blocs[DATA+2])
    exiger(entree[64:75] == b"BOOTX64 EFI", "Entrée du chargeur")
    entree[64:75] = b"BOOTAA64EFI"
    blocs[DATA+2] = entree
    chemin = cd / "boot/esp.bin"
    with chemin.open("xb") as fichier:
        fichier.truncate(PART*S)
        for secteur, data in blocs.items():
            exiger(0 <= secteur*S < PART*S and secteur*S+len(data) <= PART*S, "Étendue FAT")
            fichier.seek(secteur*S)
            fichier.write(data)
    attendu = {"EFI/BOOT/BOOTAA64.EFI": pe, "LICENCES.TXT": notices()}
    exiger(fat_files(chemin.read_bytes(), (0, PART*S), "NOVAOS") == attendu, "Relecture ESP")


def preparer(archive):
    cible = "aarch64-unknown-none-softfloat"
    kernel = BASE / ("iso-" + cible) / "novaos"
    acteur = kernel.with_name("acteur.elf")
    cargo = BASE / "iso-cargo" / cible / "release/novaos"
    exiger(digest(kernel) == digest(cargo) and kernel.read_bytes().count(acteur.read_bytes()) == 1
           and kernel.read_bytes()[18:20] == b"\xb7\x00", "Image ou acteur Arm")
    exiger(set(re.findall(r"/gicv([23])\.rs(?:\s|$)", cargo.with_suffix(".d").read_text())) == {"2"},
           "GICv2 requis")
    recette = PREP / "armvirt-smp.sh"
    exiger(digest(recette) == "83f7a4d3566a46d2a4fb53819f1dc623b8068f9ef9cbb3b08f87aa843e7ff187",
           "Recette de CD différente")
    # Conserver la politique Limine et les contrôles du CD historique.
    script = recette.read_text()
    exiger(script.count("cmdline: smp-test") == 1, "Entrée du chargeur")
    # La recette figée utilise pyfatfs, absent du profil Foundation.
    # Réutiliser sa préparation du chargeur et son emballage ISO de part et d'autre de l'ESP.
    debut = script[:script.index('"$py" -B - <<')]
    fin = script[script.index("xorriso -as mkisofs"):]
    sp.run(["sh", "-c", debut.replace("cmdline: smp-test", "cmdline: ethernet-bail-ram"),
            recette, D, archive, sys.executable, kernel], check=True)
    cd = D/"cd-arm"
    esp(cd)
    sp.run(["sh", "-ec", 'r="$1"\n' + fin, recette, D], cwd=cd, check=True)
    iso = D / "arm-smp.iso"
    def lire(p):
        return sp.check_output(["/usr/bin/tar", "-xOf", iso, p])
    exiger(lire("boot/esp.bin") == (cd/"boot/esp.bin").read_bytes()
           and lire("boot/novaos.elf") == kernel.read_bytes()
           and lire("limine.conf") == (NOVA/"boot/limine.conf").read_bytes()
           + b"    cmdline: ethernet-bail-ram\n", "Contenu du CD")
    recu = NOVA.parent / "components/.novacoreutils.json"
    return iso, dict(kernel=digest(kernel), acteur=digest(acteur), cd=digest(iso),
                     recu=digest(recu), revision=json.loads(recu.read_text())["novaOS"])


def inspecter(p):
    brut = p.read_bytes()
    historique = []
    etat = records(brut, historique)
    interdits = {*BASES, "SecureBootEnable", "CustomMode", "certdb", "VendorKeysNv"}
    exiger(all(n not in interdits and (n, g) != LIMINE for n, g, _, _ in historique)
           and not verifier_journal(brut, {}, LIMINE), "Historique Arm hors accord")
    return dict(fichier=empreinte(brut), bases={n: "absente" for n in BASES},
                variables=sorted(n for n, _ in etat))


def executer(iso, fd, preuve, grand=False):
    args = ["qemu-system-aarch64", "-machine", "virt,gic-version=2", "-accel", "tcg",
            "-cpu", "cortex-a72", "-m", "4096" if grand else "384", "-smp", "1", "-display", "none",
            "-nodefaults", "-nic", "none", "-device", "ramfb", "-device", "virtio-scsi-pci",
            "-drive", f"if=none,id=cd,file={iso},format=raw,readonly=on,media=cdrom",
            "-device", "scsi-cd,drive=cd,bootindex=1", "-serial", "file:serie.log",
            "-no-shutdown", "-no-reboot", "-drive", f"if=pflash,unit=0,format=raw,readonly=on,file={FW}",
            "-drive", "if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/101,file.locking=off"]
    for f in fd:
        args += ["-add-fd", f"fd={f.fileno()},set=101,opaque=banque-arm"]
    preuve["commande"] = args
    serie = D / "serie.log"
    with (D/"qemu.log").open("xb") as log, sp.Popen(
            args, cwd=D, stdin=sp.DEVNULL, stdout=log, stderr=log,
            pass_fds=tuple(f.fileno() for f in fd)) as vm:
        try:
            fin = time.monotonic() + 180
            while vm.poll() is None and time.monotonic() < fin:
                texte = serie.read_text(errors="replace") if serie.exists() else ""
                if "SMP arret motif=" in texte or "Panique" in texte:
                    break
                time.sleep(.15)
        finally:
            if vm.poll() is None:
                vm.terminate()
            try:
                vm.wait(timeout=10)
            except sp.TimeoutExpired:
                vm.kill()
                vm.wait()
                raise
    preuve["resultat"] = relire(serie.read_text(errors="replace"), "EL0")


def campagne(archive, grand=False):
    import shutil
    exiger(NOVA.parent == BASE/"system" and BASE.parents[1].name == "OS-build"
           and BASE.parent.name == "NovaOS" and PARTAGE.resolve(strict=True) == PARTAGE
           and D.parent.resolve(strict=True) == D.parent and shutil.disk_usage(BASE).free > 32 << 30,
           "Emplacement ou réserve")
    sp.run([sys.executable, "-B", NOVA.parent/"components/novacoreutils.py", "check"], check=True)
    D.mkdir(mode=0o700)
    iso, preuve = preparer(archive)
    verrou = {}
    suivi = {}
    copie = D / "admission.fd"
    try:
        with live.qualification(PARTAGE, verrou, action="Ethernet EL0 ArmVirt GICv2"):
            exiger((digest(FW), digest(ORIGINAL)) == ATTENDUS and not records(ORIGINAL.read_bytes()),
                   "Originaux inactifs Arm")
            preuve["avant"] = ATTENDUS
            with copie.open("xb") as sortie:
                try:
                    sortie.write(ORIGINAL.read_bytes())
                    sortie.close()
                    copie.chmod(0o400)
                    with utilisation(copie, suivi, attendu=ATTENDUS[1], inscriptible=True,
                                     verifier_politique=inspecter) as fd:
                        executer(iso, fd, preuve, grand)
                finally:
                    sortie.close()
                    copie.unlink()
                    preuve["retrait"] = not copie.exists()
                    preuve["apres"] = (digest(FW), digest(ORIGINAL))
                    exiger(preuve["retrait"] and preuve["apres"] == ATTENDUS
                           and digest(iso) == preuve["cd"], "Restitution Arm")
    finally:
        preuve.update(controle=suivi, verrou=verrou)
        (D/"controle.json").write_text(json.dumps(preuve, indent=2) + "\n")


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] in ("campagne","campagne4g"):
        campagne(Path(sys.argv[2]).resolve(strict=True), sys.argv[1]=="campagne4g")
    elif len(sys.argv) == 3 and sys.argv[1] == "relire":
        print(json.dumps(relire(Path(sys.argv[2]).read_text(errors="replace"), "EL0")))
    else:
        raise SystemExit("campagne ou campagne4g archive-limine | relire serie.log")
