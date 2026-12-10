# SPDX-License-Identifier: MIT
"""Relire les témoins historiques à la révision du lot 2, avec leurs oracles d'origine."""
import json
from pathlib import Path
import subprocess
import sys
from relire import ICI, KERNEL, REV, exiger, lire, precedent, sha

sys.path.insert(0,str(ICI.parent/"v025-net4"))
import preuves as net


def stockage(a,mode,recu):
    b=lire(a/(mode+".json"))
    exiger(b["revision"]==REV and b["receipt"]==recu,"ancien profil")
    racine=a/(mode+"-executer")
    c=lire(racine/"controle.json")
    ref=lire(a/("suite_"+mode+"-campagne")/"controle.json")
    exiger(c["verrou"]["liberation"] and c["retrait_sous_verrou"] and
           c["original"]==c["original_final"]==ref["original"] and c["code"]==ref["code"],"magasin")
    avant=c["original"]
    bases=ref["final"]["bases"]
    init={"certdb":"04000000","VendorKeysNv":"01"}
    resultats=[]
    for i,(cas,p) in enumerate(zip((3,11,15),c["passages"],strict=True)):
        d=racine/str(i)
        raw=(d/"trace").read_bytes()
        cmd=p["commande"]
        exiger(p["avant"]["fichier"]==avant and p["avant"]["bases"]==bases==p["apres"]["bases"]
               and p["avant"]["exceptions"]==(init if i else {}) and p["apres"]["exceptions"]==init,"variables")
        avant=p["apres"]["fichier"]
        exiger(p["sortie"]==33 and p["trace"]==sha(raw) and p["image"]==b["images"][str(cas)]["pe"]
               and cmd[cmd.index("-m")+1]=="384" and cmd[cmd.index("-nic")+1]=="none","profil")
        serie=[s for s in (d/"serie.log").read_text().splitlines()
               if s.startswith(("RETRAIT ","GARDE ","VOISIN ","SUITE "))]
        r=precedent.lecture(d,cas,mode,b["double"],raw.decode("ascii").splitlines(),serie)
        resultats.append(dict(cas=cas,decision=r["decision"],lectures=r["lectures"]))
    exiger(avant==c["final"]["fichier"],"fin de chaîne")
    return resultats


def ethernet(a,machine,recu):
    arm=machine=="arm"
    d=a/machine
    j=net.arm(d) if arm else net.q35(d)
    builds=[json.loads(s) for s in (a/"build").read_text().splitlines() if s.startswith('{"acteur.elf":')]
    exiger(len(builds)==2,"deux ISA")
    b=builds[int(arm)]
    exiger(b[".novacoreutils.json"]==recu,"reçu du pilote")
    if arm:
        exiger(j["revision"]==REV and j["recu"]==recu and j["acteur"]==b["acteur.elf"] and
               j["kernel"]==b["novaos"],"Arm")
    else:
        meta=lire(d/"entrees.json")
        exiger(meta["revision"]==REV and all(meta[k]==v for k,v in b.items()),"Q35")
    cmd=j["commande"]
    for k,v in [("-m","384"),("-smp","1"),("-nic","none"),
                ("-machine","virt,gic-version=2" if arm else "q35,accel=tcg,smm=on,sata=off")]:
        exiger(cmd.count(k)==1 and cmd[cmd.index(k)+1]==v,k)
    serial=d/"serie.log"
    verdict=json.loads(subprocess.check_output([sys.executable,"-B",net.V/f"isolation_{machine}.py","relire",serial]))
    exiger(verdict==j["resultat"] and [x["generation"] for x in verdict["net4"]]==list(range(10,20)),"cycles")
    lignes=[s for s in serial.read_bytes().splitlines(keepends=True) if s.startswith(b"BAIL ")]
    attendu=lire(ICI.parent/"v025-pcie-voisins/isolation.json")[machine]["bail_sha256"]
    exiger(len(lignes)==1771 and sha(b"".join(lignes))==attendu,"baux historiques")
    for nom,n in [("contre",783),("negatifs",30)]:
        exiger((d/nom).read_text().split()[-3:]==[str(n),"altérations","refusées"],nom)
    return dict(cycles=10,bail_sha256=attendu,alterations_net4=783,alterations_isolation=30)


if __name__=="__main__":
    a=Path(sys.argv[1])
    p=a/"tech.json"
    exiger(lire(p)["novaOS"]==REV and lire(p)["novaKernel"]["commit"]==KERNEL,"révisions")
    h=sha(p.read_bytes())
    print(json.dumps({**{m:stockage(a,m,h) for m in ("nvme","ahci")},
                      **{m:ethernet(a,m,h) for m in ("q35","arm")}},indent=2))
