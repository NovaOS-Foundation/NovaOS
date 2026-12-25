# SPDX-License-Identifier: MIT
"""Rejouer les binaires NET4 de 384 Mio dans une seconde racine à 4 Gio."""
import json
import os
from pathlib import Path
import subprocess as sp
from campagne import changer, sources, REV
from temoins import exige, reçu, sha


def main():
    lot = os.environ["LOT"]
    exige(lot.endswith("-paire") and Path(lot).name == lot, "nom de campagne")
    racine = Path.cwd().resolve().parents[2]/"OS-build/NovaOS"
    dst = racine/lot
    src = racine/(lot.removesuffix("-paire")+"-net4")
    a = Path(os.environ["ARCHIVE"])
    exige(a.is_absolute() and a.name == "paire", "archive")
    précédent = a.with_name("net4")
    for d, e in ((dst,a), (src,précédent)):
        reçu(e)
        exige(d.resolve()==d and (d/"system/components/.novacoreutils.json").read_bytes()
              ==(e/"tech.json").read_bytes(), "assemblage")
    historique = sources()
    local = Path(__file__).read_bytes()
    builds = [json.loads(s) for s in (précédent/"build").read_text().splitlines()
              if s.startswith('{"acteur.elf":')]
    empreintes = {}
    for cible, machine, b in zip(("x86_64-unknown-none","aarch64-unknown-none-softfloat"),
                                 ("q35","arm"), builds, strict=True):
        arm = machine=="arm"
        meta = json.loads((précédent/machine/("controle.json" if arm else "entrees.json")).read_bytes())
        exige(meta["revision"]==REV and meta["kernel" if arm else "novaos"]==b["novaos"]
              and meta["acteur" if arm else "acteur.elf"]==b["acteur.elf"], "origine du boot à 384 Mio")
        for nom in ("acteur.elf","novaos"):
            empreintes[Path("iso-"+cible)/nom] = b[nom]
        cargo = Path("iso-cargo")/cible/"release/novaos"
        empreintes[cargo] = b["novaos"]
        empreintes[cargo.with_suffix(".d")] = sha(src/cargo.with_suffix(".d"))
    for rel, h in empreintes.items():
        p, q = src/rel, dst/rel
        exige(p.resolve()==p and q.resolve()==q and sha(p)==h, "origine des fichiers")
        q.parent.mkdir(parents=True,exist_ok=True)
        with q.open("xb") as f:
            f.write(p.read_bytes())
        exige(sha(q)==h, "copie")
    with (a/"build").open("x") as f:
        print("NET4 repris du démarrage à 384 Mio, sans recompilation",file=f)
        for b in builds:
            print(json.dumps(b),file=f)
    env = changer(historique["env.zsh"].decode(),"1bd33d4189aa1f8608e046cd0ec7b4b6a614a380",REV)
    texte = changer(historique["invite.zsh"].decode(),"source novaOS/docs/validation/v025-anneaux-invites/env.zsh",env)
    texte = changer(texte,'run "$py" -B "$F/construire_isolation.py" "--$profil" >"$a/build" 2>&1',
                    '(cd "$S" && "$py" -B components/novacoreutils.py check)')
    texte = changer(texte,"$S/$I/relire.py","$S/$V/lire_pages.py")
    try:
        sp.run(["zsh","-c",texte,"invite","net4","campagne4g"],check=True)
    finally:
        exige(historique==sources() and Path(__file__).read_bytes()==local,"intégrité")
        for rel,h in empreintes.items():
            exige(sha(src/rel)==sha(dst/rel)==h, "entrée modifiée")


if __name__=="__main__":
    main()
