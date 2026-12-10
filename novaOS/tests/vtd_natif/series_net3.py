# SPDX-License-Identifier: MIT
"""Une campagne Q35, une copie inactive. Le parent ne lit jamais la copie."""
import importlib.util
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

V = Path("novaOS/tests/vtd_natif")
SYSTEM = Path.cwd().resolve()
BASE = SYSTEM.parent
ROOT = BASE/"OS-build/vtd-remise-materielle"
PINS = dict(direct="3be0fee92b2f6a52209990fd5d3e8cd22782ae6c",
            net2="70d6012cc9c5affa91d93de408161cbc834d8d83",
            net3="7cc8486bdf154082b4d52b957ef48a25220454aa")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_text())


def schedule():
    # Chaque révision occupe deux fois chaque position. Contrôle séparé
    # avec horloge virtuelle liée aux instructions, sans changer l'image.
    groups = list(itertools.permutations(PINS))
    for k, group in enumerate(groups + [groups[0],groups[3],groups[4]]):
        for name in group:
            yield f"{k:02d}-{name}", name, k >= len(groups)


def source(name):
    if name == "net3":
        return SYSTEM
    return BASE.with_name(BASE.name+"-"+name)/"system"


def inputs(name):
    return source(name).parent/"OS-build/vtd-remise-materielle/isolation"


def module():
    # Lancement depuis l'assemblage mesuré. Les fonctions de campagne
    # proviennent de la revue. Les auxiliaires restent ceux de l'assemblage.
    sys.path.insert(0,str(SYSTEM/V))
    spec = importlib.util.spec_from_file_location("lanceur", Path(__file__).with_name("isolation_q35.py"))
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    require(q.f.R==ROOT,"racine")
    return q


def child(tag, previous, digest):
    _,name,icount = next(row for row in schedule() if row[0]==tag)
    q=module()
    q.demarrer(q.f.charger(False),ROOT/tag,digest,previous,
               lecteur=source(name)/V/"isolation_q35.py",compter=icount)


def campaign():
    q=module()
    b=q.f.charger(True)
    from mmio import accord
    inputs("net3").mkdir()
    q.image(b,inputs("net3"))
    images={}
    for name,pin in PINS.items():
        root=source(name)
        sp.run([sys.executable,"-B","components/novacoreutils.py","check"],cwd=root,check=True)
        meta=read(inputs(name)/"entrees.json")
        receipt=root/"components/.novacoreutils.json"
        require(read(receipt)["novaOS"]==meta["revision"]==pin,"révision")
        require(q.empreinte(receipt.read_bytes())==meta[receipt.name],"reçu")
        for file in ("novaos","acteur.elf"):
            require(q.empreinte((root.parent/"iso-x86_64-unknown-none"/file).read_bytes())==meta[file],file)
        images[name]=meta["image"]
    previous=b.OFF
    q.f.creer(b,images["direct"])
    try:
        for tag,name,icount in schedule():
            require(shutil.disk_usage(BASE).free>32<<30,"réserve")
            dst=ROOT/tag
            dst.mkdir()
            # Même image, montée en snapshot par QEMU. Aucun lien vers un magasin.
            shutil.copyfile(inputs(name)/"demarrage.img",dst/"demarrage.img")
            accord(ROOT,"initialisation-ovmf-a8",fichier=previous,firmware=b.FW_SHA,
                   image=images[name],essai=str(dst))
            start=time.monotonic()
            sp.run([sys.executable,"-B",__file__,"boot",tag,previous,images[name]],check=True)
            j=read(dst/"controle.json")
            r=j["ovmf"]
            require(j["verrou_libere"] and r["avant"]["fichier"]==previous and
                    r["avant"]["bases"]==r["apres"]["bases"],"continuité")
            require(len(r["resultat"].get("net3" if name=="net3" else "net2",[]))==
                    (4 if name=="net3" else 2),"profil")
            previous=r["apres"]["fichier"]
            print(tag, "icount" if icount else "tcg", round(time.monotonic()-start,3),flush=True)
    finally:
        b.retirer(ROOT)


if __name__=="__main__":
    os.umask(0o077)
    if sys.argv[1:]==["campagne"]:
        campaign()
    elif len(sys.argv)==5 and sys.argv[1]=="boot":
        child(*sys.argv[2:])
    else:
        raise SystemExit("series_net3.py campagne")
