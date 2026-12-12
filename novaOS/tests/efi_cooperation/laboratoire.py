# SPDX-License-Identifier: MIT
"""Remise EFI sous Q35 TCG uniquement. Utiliser l'assemblage et le Python du banc."""
import hashlib
import json
import os
import resource
import shutil
from pathlib import Path
import subprocess as sp
import sys

NOVA = Path(__file__).resolve().parents[2]
BASE = NOVA.parent.parent
PARTAGE = BASE.parents[2] / "OS-worktrees"
sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
import regression
import developpement as b
sys.path.insert(0, str(NOVA / "tests/vtd_natif"))
from mesure_foundation import original_inactif, exiger
from mmio import accord, qualification
from confinement_local import restreindre


def digest(p):
    exiger(p.is_file() and p == p.resolve(strict=True), "Fichier ordinaire direct")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def code_verifie(source, attendu):
    # Le répertoire partagé Homebrew est un lien. Seul le code OVMF
    # épinglé peut venir de cette indirection. QEMU reçoit le chemin résolu.
    code = source.resolve(strict=True)
    exiger("," not in str(code) and digest(code) == attendu, "Code OVMF")
    return code


def ecrire(p, v):
    with p.open("x") as f:
        json.dump(v, f, indent=2)
        f.write("\n")


def vm(d, image, fds, preuve, code, mio, vtd=False):
    lecture, fd = fds
    exiger("," not in str(image) + str(d), "Chemin QEMU")
    args = ["qemu-system-x86_64", "-machine", "q35,accel=tcg,smm=on,sata=off",
            "-global", "driver=cfi.pflash01,property=secure,value=on", "-cpu", "max,-x2apic",
            "-smp", "1", "-m", str(mio), "-nodefaults", "-nic", "none", "-display", "none",
            "-monitor", "none", "-serial", "file:" + str(d/"serie.log"), "-no-reboot",
            "-drive", f"if=pflash,unit=0,format=raw,readonly=on,file={code}",
            "-add-fd", f"fd={fd.fileno()},set=95,opaque=banque-privee",
            "-add-fd", f"fd={lecture.fileno()},set=95,opaque=lecture-banque",
            "-drive", "if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
            "-drive", f"if=none,id=esp,format=raw,readonly=on,file={image}"]
    if vtd:
        # Retirer le disque du profil historique. La seule entrée de démarrage
        # est le PE du banc, chargé directement par OVMF via fw_cfg.
        assert args[-2] == "-drive" and "id=esp," in args[-1]
        args = args[:-2] + ["-kernel", str(image), "-device", "intel-iommu,intremap=on,eim=off",
                            "-device","edu,addr=04.0","-device","edu,addr=05.0",
                            "-trace","enable=vtd_*","-D",str(d/"unite.log"),
                            "-S","-qmp","unix:controle.sock,server=on,wait=off",
                            "-chardev","socket,id=borne,path=borne.sock,server=on,wait=off",
                            "-device","isa-serial,iobase=0x5e0,irq=3,chardev=borne"]
    else:
        args += ["-device","virtio-blk-pci,drive=esp,bootindex=1"]
    voisin = image.stem.split("-")[0] if vtd else None
    if voisin in ("suite_nvme","suite_ahci","hybride_nvme","hybride_ahci"):
        import suite
        args += suite.disque(d,voisin.split("_")[1],preuve)
    elif voisin in ("nvme","ahci"):
        import voisins
        args += voisins.disque(d,voisin,preuve)
    preuve["commande"] = args
    args += [
             "-device","isa-debug-exit,iobase=0xf4,iosize=4",
             "-debugcon","file:"+str(d/"trace")]
    with (d/"qemu.log").open("xb") as err:
        if vtd:
            import observation
            r = observation.demarrer(args,d,image,err,(lecture.fileno(),fd.fileno()),preuve.get("suite"))
        else:
            r = sp.run(args, cwd=d, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=err,
                       pass_fds=(lecture.fileno(),fd.fileno()), timeout=150)
    if voisin in ("nvme","ahci","suite_nvme","suite_ahci","hybride_nvme","hybride_ahci"):
        exiger(digest(d/"temoin.raw")==preuve["temoin"], "Image témoin modifiée")
    if "suite" in preuve:
        exiger(digest(d/"reserve.raw")==preuve["reserve"], "Voisin modifié")
    preuve["sortie"] = r.returncode
    exiger(r.returncode == 33, "Sortie Q35 inattendue")


def campagne(root, images, memoires=None, *, vtd=False, scenarios=None):
    if memoires is None:
        memoires = [384] * len(images)
    exiger(len(images) == len(memoires) > 0 and
           all(m in (384, 4096, 16384, 32768, 65536, 131072) for m in memoires), "Profils RAM")
    espace = (BASE/"OS-build").resolve(strict=True)
    exiger(root.parent == espace and not root.exists(), "Sortie privée neuve sous OS-build")
    for p, sha in images:
        exiger(p.parent == espace and digest(p) == sha, "Identité de l'image")
    root.mkdir(mode=0o700)
    banque = root/"inactif/admission.fd"
    verrou = {}
    rapport = dict(verrou=verrou, passages=[])
    try:
        with qualification(PARTAGE, verrou, action=("Remise EFI, VT-d et deux EDU sans NIC" if vtd else "Remise EFI, virtio en lecture seule sans NIC")):
            restreindre()
            original = original_inactif()["inactif"]
            initial = b.records(original)
            db, = (b.h(v[1]) for k, v in initial.items() if k[0] == "db")
            code = code_verifie(b.FW, b.FW_SHA)
            rapport.update(original=b.h(original), code=b.FW_SHA)
            banque.parent.mkdir(mode=0o700)

            def inspecter(p):
                brut = p.read_bytes()
                etat = b.records(brut)
                bases = b.comparer_bases(initial, etat, db)
                exiger(etat.get(regression.LIMINE) == initial.get(regression.LIMINE), "Chargeur")
                return dict(fichier=b.h(brut), bases=bases,
                            exceptions=b.verifier_journal(brut, bases, regression.LIMINE))

            def appliquer(profil, **param):
                # Décision permanente du projet, strictement limitée à cette copie inactive.
                accord(root, profil, **param)
                b.verifier_accord(profil, banque, **param)

            precedent = b.OFF
            appliquer("copie-execution-a8", magasin=b.OFF, firmware=b.FW_SHA, image=images[0][1])
            with banque.open("xb") as f:
                ident = os.fstat(f.fileno())
                f.write(original)
            try:
                banque.chmod(0o400)
                for nom, (p, sha) in zip(map(str, range(len(images))), images, strict=True):
                    d = root/nom
                    d.mkdir(mode=0o700)
                    passage = dict(profil=nom, image=sha)
                    if scenarios is not None:
                        exiger(len(scenarios)==len(images), "scénarios")
                        passage["suite"] = scenarios[int(nom)]
                    rapport["passages"].append(passage)
                    exiger(digest(p) == sha and code_verifie(b.FW, b.FW_SHA) == code, "Entrées")
                    appliquer("initialisation-ovmf-a8", fichier=precedent, firmware=b.FW_SHA,
                              image=sha, essai=str(d))
                    with b.utilisation(banque, passage, attendu=precedent, inscriptible=True,
                                       verifier_politique=inspecter) as fds:
                        # TCG sans préallocation. Sur Darwin, ru_maxrss est exprimé
                        # en octets. Suspendre la montée si la résidence devient forte.
                        exiger(shutil.disk_usage(espace).free >= 34 << 30, "Réserve")
                        exiger(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss < 6 << 30,
                               "Pic des enfants du banc")
                        vm(d, p, fds, passage, code, memoires[int(nom)], vtd)
                        passage["pic_enfants_octets"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
                    precedent = passage["apres"]["fichier"]
                    exiger(digest(p) == sha, "Image modifiée")
                    passage["trace"] = digest(d/"trace")
            finally:
                rapport["original_final"] = b.h(original_inactif()["inactif"])
                exiger(rapport["original_final"] == b.OFF and code_verifie(b.FW, b.FW_SHA) == code, "Originaux")
                rapport["final"] = inspecter(banque)
                dernier = next((p["apres"]["fichier"] for p in reversed(rapport["passages"])
                                if "apres" in p), b.OFF)
                exiger(rapport["final"]["fichier"] == dernier and os.path.samestat(ident, banque.lstat())
                       and banque.stat().st_nlink == 1, "Conserver la copie pour arbitrage")
                banque.unlink()
                rapport["retrait_sous_verrou"] = not banque.exists()
    finally:
        ecrire(root/"controle.json", rapport)


def lecteur():
    import runpy
    return runpy.run_path(str(Path(__file__).with_name("relire.py")))["verifier"]


if __name__ == "__main__":
    verifier = lecteur()
    espace = BASE/"OS-build"
    entree = json.loads((espace/"images.json").read_text())
    root = espace/"efi"
    campagne(root, [(espace/f"efi-{i}.raw", entree[str(i)]["image"]) for i in range(6)])
    verifier(root, entree)
