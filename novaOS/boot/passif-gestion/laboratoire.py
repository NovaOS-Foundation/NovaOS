# SPDX-License-Identifier: MIT
"""P25-2 sous Q35 TCG uniquement. Utiliser l'assemblage et le Python du banc."""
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


def relire(serie, nom):
    lignes = [s.rstrip() for s in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", serie).splitlines() if s.strip()]
    lignes = lignes[lignes.index("NOVAOS P25-2 / OBSERVATION / A8 FERME")+1:]
    donnees = []
    i = 0
    while True:
        i += 1
        m = re.fullmatch(r"P25-2  PAGE (\d+)/(\d+)  ID ([A-F0-9]{12})  A8 FERME  PHOTO / 18 S", lignes.pop(0))
        exiger(m and int(m[1]) == i, "Titre")
        if i == 1:
            total, ident = int(m[2]), m[3]
        exiger(1 <= i <= total <= 10 and (int(m[2]), m[3]) == (total, ident), "Pages mélangées")
        fin = lignes.index(f"PHOTO {i}/{total} PRETE")
        page, lignes = lignes[:fin], lignes[fin+1:]
        if i == total:
            exiger(page.pop() == "FIN P25-2 / EXTINCTION DEMANDEE APRES CET ECRAN", "Fin")
            somme = page.pop()
        exiger(1 <= len(page) <= 16 and (i == total or len(page) == 16)
               and all(s.isascii() and len(s) <= 78 for s in page), "Géométrie")
        donnees.extend(page)
        if i == total:
            break
    h = hashlib.sha256("\n".join(donnees).encode()).hexdigest().upper()
    exiger(not lignes and somme == "SHA256 "+h and ident == h[:12], "Somme ou fin")
    if nom in ("commun", "X", "Y"):
        exiger(donnees == ["STOP "+dict(commun="PROFIL PCI ABSENT", X="POSITION DOUBLE", Y="SOUS-SYSTEME HORS CIBLE")[nom]], "Refus")
    else:
        exiger(nom in ("D","M") and donnees[0].startswith("PROFIL PCI "+nom+" ")
               and donnees[-1].startswith("DEUX LECTURES CONCORDANTES"), "Identité")
        exiger("RACINES 1  GESTIONS 1  ENFANTS PCI "+("1" if nom=="D" else "2") in donnees, "Relations")
        exiger(any("R=DANS IMAGE" in s for s in donnees)
               and any(s.startswith("PATH SHA256 ") for s in donnees), "Image")
        if nom == "M":
            exiger({"RESERVE IMAGE PARTAGEE","RESERVE ENFANT","RESERVE STOCKAGE OU BOOT"} <= set(donnees)
                   and any("BLOC=1" in s for s in donnees)
                   and any("A0171001-" in s and " N1 " in s for s in donnees), "Partage ou stockage")
    return donnees


def photographier(proc, d, limite):
    serie = d/"serie.log"
    instants = []
    while proc.poll() is None and time.monotonic() < limite:
        pages = re.findall(rb"PHOTO (\d+)/(\d+) PRETE", serie.read_bytes()) if serie.exists() else []
        if len(pages) > len(instants):
            i, n = map(int, pages[-1])
            exiger(i == len(instants)+1 and i <= n <= 11, "Ordre photo")
            instants.append(time.monotonic())
            time.sleep(.25)
            cmd = dict(execute="screendump", id=str(i), arguments=dict(filename=f"{i}.ppm"))
            proc.stdin.write(json.dumps(cmd).encode()+b"\n")
            proc.stdin.flush()
            if i == n:
                return instants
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
            "-device", "virtio-blk-pci,drive=cle,bootindex=1"]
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
                temps = photographier(proc, d, debut+260)
            preuve["sortie"] = proc.wait(timeout=max(1, debut+270-time.monotonic()))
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
        ids = [str(i+1) for i in range(len(temps))]
        exiger([e for e in evenements if "id" in e] == [dict(id=i, **{"return": {}}) for i in ids], "QMP")
        preuve["ppm_a_relire"] = [digest(d/(i+".ppm")) for i in ids]
        preuve["durees_hote"] = [y-x for x,y in zip(temps,temps[1:]+[time.monotonic()])]
        exiger(min(preuve["durees_hote"]) >= 15, "Temps de lecture hôte")
    preuve["arret"] = arrets[0]


def campagne(root, images, video, complement=False):
    lecteur = relire
    if complement:
        from complement import laboratoire as lecteur
    espace = (BASE/"OS-build").resolve(strict=True)
    exiger(root.parent == espace and not root.exists(), "Sortie privée neuve sous OS-build")
    for p, sha in images:
        exiger(p.parent == espace and digest(p) == sha, "Identité de l'image")
    root.mkdir(mode=0o700)
    banque = root/"inactif/admission.fd"
    verrou = {}
    rapport = dict(verrou=verrou, passages=[])
    try:
        with qualification(PARTAGE, verrou, action="P25-2, virtio en lecture seule sans NIC"):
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
                for nom, (p, sha) in zip(("commun", "D", "M", "X", "Y"), images, strict=True):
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
                    passage["ecran"] = lecteur((d/"serie.log").read_text(), nom)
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
    cli.add_argument("sortie", type=Path)
    cli.add_argument("--complement", action="store_true", help="P25-2B Dynabook")
    a = cli.parse_args()
    base = BASE/"OS-build"
    jeux = json.loads((base/"images.json").read_text())
    campagne(a.sortie, [(base/(n+".raw"), jeux[n]["image"]) for n in ("commun","D","M","X","Y")], True, a.complement)
