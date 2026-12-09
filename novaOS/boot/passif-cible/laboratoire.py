# SPDX-License-Identifier: MIT
"""P25-1 sous Q35 TCG uniquement. Utiliser l'assemblage et le Python du banc."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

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


def relire(serie, labo):
    lignes = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", serie).splitlines()
    modele = "LAB UNIQUEMENT / DONNEES FICTIVES"
    debut = "LAB Q35 SEUL" if labo else (
        "NOVAOS P25-1 PASSIF / ARRET DEMANDE APRES 90 S")
    extrait = [s for s in lignes[lignes.index(debut):] if s]
    ferme, fin = "A8 FERME / AUCUNE ADMISSION", "FIN P25-1 / PHOTO"
    suite = ["PCI_IO OUVERTURES 2", "DRIVER 1 ENFANT 0", "ROOT->NIC LIGNES 1 OUVERTURES 1",
             "2 LECTURES / GEOMETRIE HISTORIQUE", fin]
    attendu = ([debut, "Q35 LPC 29188086 / RACINE UNIQUE", modele, ferme, "D TGP 00:1F.6 15FC/20 BAR 84400000",
                "00:1F.0 A082/20 LGMR[98]=84410001", "VETO RECOUVREMENT",
                "NIC[04]=00100006", *suite, modele, ferme, "M ALX 03:00.0 E0A1/10 BAR DF100000",
                "00:1C.3 A113/F1 [3C]=00000000", "MSIX D8=000F0011 DC=00000F08 E0=00002000",
                "VETO PAGE +1000", "NIC[04]=00100007", *suite, "FIN LAB FICTIF"]
               if labo else [debut, ferme, "STOP LPC INCONNU 29188086", fin])
    exiger(extrait == attendu, "Écran incomplet ou inattendu")
    return extrait


def photographier(proc, d, limite):
    # La série déclenche la prise de vue. L'image devra être relue séparément.
    fin = b"FIN LAB FICTIF" if d.name == "fictif" else b"FIN P25-1 / PHOTO"
    serie = d/"serie.log"
    while proc.poll() is None and time.monotonic() < limite:
        if serie.is_file() and fin in serie.read_bytes():
            time.sleep(.25)
            cmd = dict(execute="screendump", id="photo", arguments=dict(filename="console.ppm"))
            proc.stdin.write(json.dumps(cmd).encode()+b"\n")
            proc.stdin.flush()
            return
        time.sleep(.05)
    raise RuntimeError("Marqueur absent avant extinction ou délai")


def vm(d, image, fds, preuve, code, video):
    lecture, fd = fds
    exiger("," not in str(image) + str(d), "Chemin QEMU")
    args = ["qemu-system-x86_64", "-machine", "q35,accel=tcg,smm=on,sata=off",
            "-global", "driver=cfi.pflash01,property=secure,value=on", "-cpu", "max,-x2apic",
            "-smp", "1", "-m", "384", "-nodefaults", "-nic", "none", "-display", "none",
            "-monitor", "none", "-serial", "file:" + str(d/"serie.log"), "-no-reboot", "-qmp", "stdio",
            "-drive", f"if=pflash,unit=0,format=raw,readonly=on,file={code}",
            "-add-fd", f"fd={fd.fileno()},set=95,opaque=banque-privee",
            "-add-fd", f"fd={lecture.fileno()},set=95,opaque=lecture-banque",
            "-drive", "if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
            "-drive", f"if=none,id=cle,format=raw,readonly=on,file={image}",
            "-device", "qemu-xhci,addr=05.0", "-device", "usb-storage,drive=cle,bootindex=1,removable=on"]
    if video:
        args += ["-device", "VGA,addr=02.0"]
    preuve["commande"] = args
    debut = time.monotonic()
    with (d/"qmp.log").open("xb") as out, (d/"qemu.log").open("xb") as err, sp.Popen(
            args, cwd=d, stdin=sp.PIPE, stdout=out, stderr=err,
            pass_fds=(lecture.fileno(), fd.fileno())) as proc:
        try:
            proc.stdin.write(b'{"execute":"qmp_capabilities"}\n')
            proc.stdin.flush()
            if video:
                photographier(proc, d, debut+200)
            preuve["sortie"] = proc.wait(timeout=max(1, debut+210-time.monotonic()))
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
    preuve["secondes"] = time.monotonic()-debut
    evenements = [json.loads(x) for x in (d/"qmp.log").read_text().splitlines()]
    arrets = [e["data"] for e in evenements if e.get("event") == "SHUTDOWN"]
    exiger(preuve["sortie"] == 0 and arrets == [{"guest": True, "reason": "guest-shutdown"}],
           "Extinction demandée par l'invité non constatée")
    if video:
        exiger([e for e in evenements if e.get("id") == "photo"] == [{"return": {}, "id": "photo"}],
               "Capture QMP")
        preuve["ppm_a_relire"] = digest(d/"console.ppm")
    preuve["arret"] = arrets[0]


def campagne(root, images, video):
    espace = (BASE/"OS-build").resolve(strict=True)
    exiger(root.parent == espace and not root.exists(), "Sortie privée neuve sous OS-build")
    for p, sha in images:
        exiger(p.parent == espace and digest(p) == sha, "Identité de l'image")
    root.mkdir(mode=0o700)
    banque = root/"inactif/admission.fd"
    verrou = {}
    rapport = dict(verrou=verrou, passages=[])
    try:
        with qualification(PARTAGE, verrou, action="P25-1, USB émulée sans NIC"):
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
                for nom, (p, sha) in zip(("commun", "fictif"), images, strict=True):
                    d = root/nom
                    d.mkdir(mode=0o700)
                    passage = dict(profil=nom, image=sha)
                    rapport["passages"].append(passage)
                    exiger(digest(p) == sha and code_verifie(b.FW, b.FW_SHA) == code, "Entrées")
                    appliquer("initialisation-ovmf-a8", fichier=precedent, firmware=b.FW_SHA,
                              image=sha, essai=str(d))
                    with b.utilisation(banque, passage, attendu=precedent, inscriptible=True,
                                       verifier_politique=inspecter) as fds:
                        vm(d, p, fds, passage, code, video)
                    precedent = passage["apres"]["fichier"]
                    exiger(digest(p) == sha, "Image modifiée")
                    passage["ecran"] = relire((d/"serie.log").read_text(), nom == "fictif")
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


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--video", action="store_true", help="Profil graphique distinct avec capture QMP")
    cli.add_argument("sortie", type=Path)
    for nom in ("commun", "fictif"):
        cli.add_argument(nom, type=Path)
        cli.add_argument("sha_" + nom)
    a = cli.parse_args()
    campagne(a.sortie, [(a.commun, a.sha_commun), (a.fictif, a.sha_fictif)], a.video)
