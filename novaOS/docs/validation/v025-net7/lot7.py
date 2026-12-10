# SPDX-License-Identifier: MIT
"""Recettes séquentielles, à la révision technique et sous les verrous historiques."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
SIX = ICI.parent / "v025-net6"
REV = "25ef9789b68511590ff9863b8725bb6800ef87e9"
KERNEL = "22104022e1666f8262b17a5d2ddda0817c0caaf4"
sys.path.insert(0, str(SIX))
if hashlib.sha256((SIX / "campagne.py").read_bytes()).hexdigest() != "fe3adb0cde04c0d813dbfcf27b896fbb6460082bf935b15f1d9dd811487657d6":
    raise ValueError("Recette 6")
import campagne as six

six.REV = six.TRACE = six.conserver.REV = six.regressions.REV = REV
six.regressions.KERNEL = KERNEL


def remplacer(s, a, b):
    if s.count(a) != 1:
        raise ValueError(a)
    return s.replace(a, b)


def q35():
    s = (six.BASE / "rejouer.zsh").read_text().split("export PYTHONPATH=")[0]
    for ancien, nouveau in [
        ("v025-net5", "v025-net7"),
        ("rev=" + six.ancienne, "rev=" + REV),
        ("in complet matrice;", "in complet tardif matrice;"),
        ("recette=memoire_bail", "recette=memoire_bail\n        if [[ $mode == tardif ]]; then recette=tardif_q35; fi"),
        ('"$R/conserver.py"', '"$R/lot7.py" conserver'),
        ('    run "$LAB"', '''    test ! -e "$T/OS-worktrees/.qualification-utilitaires-exclusive.lock"
    liste=$(ps -axo comm)
    [[ -n "$liste" && "$liste" != *qemu-system-* && "$liste" != *qemu-img* ]]
    run "$LAB"'''),
    ]:
        s = remplacer(s, ancien, nouveau)
    s += """
export PYTHONPATH=$S/novaOS/tests/ethernet_v1
c=$PREUVES/complet/preuves
t=$PREUVES/tardif/preuves
"$LAB" -B "$V/test_relire_bail.py" "$c" >"$PREUVES/negatifs5"
"$LAB" -B "$V/test_relire_tardif.py" "$t" "$c" >"$PREUVES/negatifs6"
"$LAB" -B "$R/lot7.py" lire-f "$PREUVES" >"$PREUVES/resultats.json"
"""
    subprocess.run(["zsh", "-c", s], check=True)


def isolation(grand):
    # Même construction et mêmes contre-épreuves, nouveau magasin temporaire.
    r = six.regressions
    brut = (r.BASE / "rejouer.zsh").read_bytes()
    if hashlib.sha256(brut).hexdigest() != r.RECETTE:
        raise ValueError("Recette PCIe 2")
    lignes = brut.decode().splitlines(keepends=True)
    s = "".join(lignes[:63] + lignes[71:74] + lignes[97:130])
    s = remplacer(s, lignes[25], f"rev={REV}\n")
    # Refuser une extraction qui aurait omis la préparation du chargeur.
    chargeur = 'run sh "$V/chargeur.sh" "$LIM" "$Q/limine"'
    if s.count(chargeur) != 1 or s.index(chargeur) > s.index('isolation_q35.py'):
        raise ValueError("Chargeur absent ou trop tardif")
    s = remplacer(s, 'mkdir "$a/q35"', 'test -s "$Q/limine/bin/BOOTX64.EFI"\nmkdir "$a/q35"')
    if grand:
        for arch in ("q35", "arm"):
            prefixe = f'isolation_{arch}.py" campagne'
            s = remplacer(s, prefixe, prefixe + "4g")
    else:
        s = remplacer(remplacer(s, "--net4", "--net3"), "profil=net4", "profil=net3")
    subprocess.run(["zsh", "-c", s], check=True)


def hotes():
    a = Path(os.environ["PREUVES"])
    b = Path(os.environ["TOP"]) / "OS-build/NovaOS" / os.environ["ID"]
    for arch, isa in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        exe = b / "OS-build/host" / arch / "validation"
        with (a / ("files-" + arch)).open("x") as f:
            print(hashlib.sha256(exe.read_bytes()).hexdigest(), flush=True, file=f)
            subprocess.run(["/usr/bin/arch", isa, exe, "--test-threads=1", "--nocapture",
                            "fin_bail::partage::bilan_par_famille_et_reemploi",
                            "fin_bail::partage::deux_profils_six_hauteurs_et_quarantaines"],
                           stdout=f, stderr=subprocess.STDOUT, check=True)


DRIVERS = "66ba20d51eabd7b7817a426c7fa557863551609b"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"


def fournisseurs(t):
    if (t["novaOS"], t["novaKernel"]["commit"], t["novaDrivers"]["commit"],
        t["novaNet"]["commit"]) != (REV, KERNEL, DRIVERS, NET):
        raise ValueError("Identités du lot 7")
    for cle in ("coreutils","novaFS","novaSDK","novaKernel","novaDrivers","novaShell","novaNet","novaAuth","novaKeyStore"):
        nom = "novacoreutils" if cle == "coreutils" else cle.lower()
        brut = subprocess.check_output(["git","show",f"{REV}:components/{nom}.lock.json"])
        if cle in ("coreutils", "novaFS"):
            attendu = {"coreutils":"277a41f0eab5d924ca9c3c749da2968290156cfc430a3b2c7b7803b15175656b",
                       "novaFS":"529926060bb8eb6b1aaf3bdcd4d984d49672a051f7b9eca085fd4cbb6075a002"}[cle]
        else:
            attendu = t[cle]["lock_sha256"]
        if hashlib.sha256(brut).hexdigest() != attendu:
            raise ValueError(nom)
    if len(t) != 10:
        raise ValueError("Neuf fournisseurs requis")


def temoins7(a):
    # Le lecteur PCIe 2 épingle Drivers littéralement dans fichier().
    # Spécialiser cette seule constante sur la source exacte, en mémoire.
    # Les reçus, preuves et lecteurs historiques restent inchangés.
    from types import ModuleType
    brut = (a / "tech.json").read_bytes()
    if hashlib.sha256(brut).hexdigest() != "9dfd8675c3462695efbf5fa02c9d2d00607943c6ef56f5f4acb929309b7ff5ea":
        raise ValueError("Reçu mesuré")
    t = json.loads(brut)
    fournisseurs(t)
    for cle in ("novaOS","novaKernel","novaDrivers","novaNet"):
        modifie = dict(t)
        if cle == "novaOS":
            modifie[cle] = "0"*40
        else:
            modifie[cle] = dict(t[cle], commit="0"*40)
        try:
            fournisseurs(modifie)
        except ValueError:
            continue
        raise ValueError("Identité erronée acceptée")
    p = six.regressions.BASE / "relire.py"
    src = p.read_bytes()
    if hashlib.sha256(src).hexdigest() != "6f06017ae7aff28a8f48676a844d271a984414a2d60ae41bf9ba595af6a523ba":
        raise ValueError("Lecteur PCIe 2")
    ancien = 't["novaDrivers"]["commit"]=="b45d81074acc65425c54c52d57370d24b0d0ab0e"'
    code = remplacer(src.decode(), ancien, f't["novaDrivers"]["commit"]=="{DRIVERS}"')
    if "relire" in sys.modules:
        raise ValueError("Utiliser un processus neuf")
    lecteur = ModuleType("relire")
    lecteur.__file__ = str(p)
    sys.modules["relire"] = lecteur
    sys.path.insert(0,str(p.parent))
    exec(compile(code, str(p), "exec"), lecteur.__dict__)
    six.regressions.verifier(a)


if __name__ == "__main__":
    os.umask(0o077)
    match sys.argv[1:]:
        case ["f"]:
            q35()
        case ["g"]:
            six.regressions.executer()
            hotes()
            temoins7(Path(os.environ["PREUVES"]))
        case ["h"]:
            isolation(True)
        case ["j"]:
            isolation(False)
        case ["conserver", b, a]:
            six.conserver.garder(Path(b), Path(a))
        case ["lire-f", a]:
            import controle
            for n in ("attente", "scelle", "pendant-msix"):
                controle.examiner(Path(a) / "tardif/preuves" / ("multi-" + n))
            six.relire(Path(a))
        case ["lire-g", a]:
            temoins7(Path(a))
        case _:
            raise SystemExit("f | g | h | j | lire-f DOSSIER | lire-g DOSSIER")
