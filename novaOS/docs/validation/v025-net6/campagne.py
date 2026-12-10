# SPDX-License-Identifier: MIT
"""Réemploi explicite des recettes épinglées des lots 5 et PCIe 2."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
BASE = ICI.parent / "v025-net5"
REV = "bbbac7f02d47738dac532e555632b2ad81035af2"
KERNEL = "5cb1b9cda7321dd27bfe0ffed4037068e754ed13"
for nom, sha in {
    "rejouer.zsh": "43d7b916f61454c5837295ecc6155bf9e89e616b9d00946ca9c59c0018135cd0",
    "conserver.py": "f425e7287ac8912f32019bdb52b03b3a72bc58adb2e6f1194ad27cb00fdff1ff",
    "rapprocher.py": "3ea4fde8659410ea3f8b52b7c19a971b5dd1d67ac267b81ce406f46e7bec73c2",
    "regressions.py": "f4376ab7f1e94360379fc16326619a87530f19b942b7341b192bbf451c5b0b56",
}.items():
    if hashlib.sha256((BASE / nom).read_bytes()).hexdigest() != sha:
        raise ValueError(nom)
sys.path.insert(0, str(BASE))
import conserver
import regressions

TRACE = "f1db5cb7443b8a71768d373b53edff1da4c8a6ed"
ancienne = conserver.REV
conserver.REV = REV
regressions.REV = TRACE
regressions.KERNEL = KERNEL


def campagne(trace=False):
    # Même laboratoire, verrou et contrôle firmware. Une copie par campagne.
    # Les trois campagnes utilisent exactement les deux mêmes ELF.
    s = (BASE / "rejouer.zsh").read_text().split("export PYTHONPATH=")[0]
    for avant, apres in [
        ("v025-net5", "v025-net6"),
        ("rev=" + ancienne, "rev=" + REV),
        ("in complet matrice;", "in complet tardif matrice;"),
        ("recette=memoire_bail", "recette=memoire_bail\n        if [[ $mode == tardif ]]; then recette=tardif_q35; fi"),
        ('"$R/conserver.py"', '"$R/campagne.py" conserver'),
    ]:
        if s.count(avant) != 1:
            raise ValueError(avant)
        s = s.replace(avant, apres)
    if trace:
        delta = subprocess.check_output(["git", "diff", "--name-only", REV, TRACE], text=True)
        if delta.splitlines() != ["novaOS/tests/vtd_natif/tardif_q35.py"]:
            raise ValueError("Le changement dépasse la collecte QMP")
        original = Path(os.environ["ORIGINAL"])
        p = json.loads((original / "provenance.json").read_bytes())
        elf = original / "cargo/x86_64-unknown-none/release/novaos"
        pilote, = (elf.parent / "build").glob("novaos-*/out/82574-natif.elf")
        if (p["revision"] != REV or p["elf"] != conserver.sha(elf)
                or p["pilote"] != conserver.sha(pilote)):
            raise ValueError("Origine des deux ELF")
        s = s.replace("rev=" + REV, "rev=" + TRACE).replace(
            "for mode in complet tardif matrice;", """
: "${ORIGINAL:?}"
original=$ORIGINAL/cargo/x86_64-unknown-none/release/novaos
for mode in tardif;""").replace('" conserver ', '" conserver-trace ')
        subprocess.run(["zsh", "-c", s], check=True)
        return
    s += """
export PYTHONPATH=$S/novaOS/tests/ethernet_v1
c=$PREUVES/complet/preuves
t=$PREUVES/tardif/preuves
"$LAB" -B "$V/test_relire_bail.py" "$c" >"$PREUVES/negatifs5"
"$LAB" -B "$V/test_relire_tardif.py" "$t" "$c" >"$PREUVES/negatifs6"
"$LAB" -B "$R/campagne.py" relire "$PREUVES" >"$PREUVES/resultats.json"
"""
    subprocess.run(["zsh", "-c", s], check=True)


def relire(root):
    import rapprocher as ancien
    import relire_tardif as six
    c, t, m = (root / n / "preuves" for n in ("complet", "tardif", "matrice"))
    recu = conserver.sha(c / "tech.json")
    if recu != conserver.sha(t / "tech.json"):
        raise ValueError("Reçus différents")
    ancien.REV, ancien.RECU = REV, recu
    bilan = ancien.rapprocher(c, m)
    x = six.b.campagne(t, supplement=(six.CAS, six.verifier))
    p = x["provenance"]
    if (p["revision"] != REV or p["recu"] != recu or x["noyau"] != bilan["complet"]["noyau"]
        or any(p[k] != bilan["complet"]["provenance"][k] for k in ("elf", "pilote"))):
        raise ValueError("Construction différente")
    a = six.lire(t / "artefacts.json")
    for n in six.CAS:
        if a[n]["demarrage.img"] != p["images"][n] or a[n]["stage/NOVAOS.ELF"] != x["noyau"]:
            raise ValueError(n)
    for k in ("original", "firmware", "bases"):
        if six.lire(t / "retrait.json")[k] != six.lire(c / "retrait.json")[k]:
            raise ValueError("Origines firmware différentes")
    bilan["tardif"] = x
    bilan["vivant"] = six.vivant(c / "multi-neuf")
    print(json.dumps(bilan, indent=2, sort_keys=True))


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["campagne"]:
        campagne()
    elif sys.argv[1:] == ["trace"]:
        campagne(True)
    elif sys.argv[1:] == ["temoins"]:
        regressions.executer()
        regressions.verifier(Path(os.environ["PREUVES"]))
    elif len(sys.argv) == 3 and sys.argv[1] == "relire":
        relire(Path(sys.argv[2]))
    elif len(sys.argv) == 3 and sys.argv[1] == "relire-temoins":
        regressions.verifier(Path(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] in ("conserver", "conserver-trace"):
        if sys.argv[1] == "conserver-trace":
            conserver.REV = TRACE
        conserver.garder(*map(Path, sys.argv[2:]))
    else:
        raise SystemExit("campagne | trace | temoins | relire DOSSIER | relire-temoins DOSSIER")
