# SPDX-License-Identifier: MIT
"""Relire les démarrages, y compris les rangs réutilisés et les rejets."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import importlib.util

# Le lecteur historique charge v025-net6/campagne sous le nom « campagne ».
ICI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("campagne_pages", ICI/"campagne.py")
pages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pages)
SOURCE, sources = pages.SOURCE, pages.sources
REV, KERNEL, DRIVERS, NET = pages.REV, pages.KERNEL, pages.DRIVERS, pages.NET
import temoins
from temoins import RECU, reçu, exige, sha, V

exige((REV, KERNEL, DRIVERS, NET) == (temoins.REV, temoins.KERNEL, temoins.DRIVERS, temoins.NET),
      "identités du lecteur")

TESTS = ICI.parents[2]/"tests/vtd_natif"
sys.path.insert(0,str(V/"v025-net4"))
import preuves


def ordre(lignes,g,tx,rx):
    def positions(début):
        return [i for i,x in enumerate(lignes) if x.startswith(f"{début} g={g} ")]
    t = positions("NET2 trame")
    c = positions("ANX case")
    m = positions("NET2 mesure")
    if tx==0:
        exige(not t and not c and not m,"trafic inattendu")
    elif rx==0:
        exige(tx==3 and len(c)==4 and len(t)==9 and not m,"asymétrie")
        exige(t[0]<c[0]<t[1]<c[1]<t[2]<c[2]<c[3]<t[3],"ordre TX")
    else:
        exige(len(c)==(8 if tx==1 else 32) and len(t)>=6,"effectifs")
        exige(t[0]<c[0]<t[1]<c[1]<t[2]<c[2]<c[3]<c[4]<c[5]<t[3]<c[6]<c[7]<t[4]<t[5],
              "première paire hors ordre")
        if tx==1:
            exige(rx==1 and len(t)==6 and not m,"ARP unique")
        else:
            exige(len(m)==6 and m[2]<c[8]<c[-1]<m[3],"tour hors intervalle")


def invités(d,nom,mio):
    a=d/nom
    reçu(a)
    profil="net3" if nom=="net3" else "net4"
    net4=profil=="net4"
    builds=[json.loads(s) for s in (a/"build").read_text().splitlines() if s.startswith('{"acteur.elf":')]
    exige(len(builds)==2,"deux constructions")
    sorties=[]
    for machine,niveau,build in zip(("q35","arm"),("Ring3","EL0"),builds,strict=True):
        arm=machine=="arm"
        p=a/machine
        j=preuves.arm(p) if arm else preuves.q35(p)
        meta=j if arm else preuves.read(p/"entrees.json")
        exige(meta["revision"]==REV and build[".novacoreutils.json"]==RECU,"identité")
        if arm:
            exige(j["recu"]==RECU and j["acteur"]==build["acteur.elf"] and j["kernel"]==build["novaos"],"Arm")
        else:
            exige(all(meta[k]==v for k,v in build.items()),"Q35")
        cmd=j["commande"]
        for k,v in [("-m",str(mio)),("-smp","1"),("-nic","none"),
                    ("-machine","virt,gic-version=2" if arm else "q35,accel=tcg,smm=on,sata=off"),
                    ("-cpu","cortex-a72" if arm else "max,-x2apic")]:
            exige(cmd.count(k)==1 and cmd[cmd.index(k)+1]==v,k)
        exige("-icount" not in cmd and (not arm or cmd[cmd.index("-accel")+1]=="tcg"),"TCG")
        série=p/"serie.log"
        def lancer(n,*args):
            return sp.check_output([sys.executable,"-B",TESTS/(n+".py"),*args])
        verdict=json.loads(lancer("isolation_"+machine,"relire",série))
        exige(verdict==j["resultat"],"verdict de campagne")
        brut=lancer("lire_pages",série,niveau,profil)
        exige(brut==(p/"bilan").read_bytes(),"verdict des pages")
        r=json.loads(brut)
        notifications = json.loads(lancer("lire_notifications", série, niveau, profil))
        exige(notifications["sha256"] == r["sha256"] and notifications["refus_hors_ligne"] == 20,
              "relecture des notifications")
        r["notifications"] = notifications
        exige(sha(série)==r["sha256"],"empreinte série")
        lignes=série.read_text().splitlines()
        bail=[x for x in série.read_bytes().splitlines(keepends=True) if x.startswith(b"BAIL ")]
        ref=preuves.read(V/"v025-pcie-voisins/isolation.json")[machine]["bail_sha256"]
        exige(len(bail)==1771 and hashlib.sha256(b"".join(bail)).hexdigest()==ref,"témoin BAIL")
        cycles=verdict[profil]
        exige(len(cycles)==(10 if net4 else 12),"cycles")
        for c in cycles:
            g=c["generation"]
            if net4 or g<14:
                exige([c[k] for k in ("tx","rx","octets_tx","octets_rx")]==[410,404,71434,71066],"comptes")
                exige(c["dialogue_sha256"]=="519f6401499f225b0bb550018737d636512eb542564823bb99d81e86c0f5ca8c"
                      and c["concordance_charge"]=="e284698f63254f24","dialogue")
            ordre(lignes,g,c["tx"],c["rx"])
            copie=list(lignes)
            if c["tx"]:
                i=next(i for i,x in enumerate(copie) if x.startswith(f"ANX case g={g} "))
                x=copie.pop(i)
                copie.insert(next(i for i,x in enumerate(copie) if x.startswith(f"NET2 trame g={g} ")),x)
            else:
                copie.append(f"ANX case g={g} ")
            try:
                ordre(copie,g,c["tx"],c["rx"])
            except (ValueError,IndexError):
                continue
            raise ValueError("ordre accepté")
        for nom_test,n in [("contre",783 if net4 else 196),("negatifs",30)]:
            exige((p/nom_test).read_text().split()[-3:]==[str(n),"altérations","refusées"],nom_test)
        exige(r["refus_hors_ligne"]==(54 if net4 else 31),"mutations des pages")
        états = r["baux"]
        exige(sum(b["rendu"] for b in états)==(6 if net4 else 8),"restitutions")
        exige(états[-1]["retenues"]==(8045 if net4 else 1038),"solde terminal")
        if sorties:
            exige(sorties[0]["baux"]==états,"décisions divergentes entre ISA")
        sorties.append({**r,"MiB":mio,"build":build,"image":meta["cd" if arm else "image"],"bail":ref,
                        "ordre":len(cycles),"isolation":30,"dialogue":783 if net4 else 196})
    return sorties


if __name__=="__main__":
    sources()
    d=Path(sys.argv[1]).resolve()
    résultat=dict(revision=REV,kernel=KERNEL,drivers=DRIVERS,net=NET,recu=RECU)
    for nom in sys.argv[2:]:
        if nom=="hotes":
            spec=importlib.util.spec_from_file_location("controle_hotes",SOURCE/"bilan.py")
            module=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            résultat[nom]=module.hôtes(d/nom)
        elif nom in ("net4","net3","paire"):
            résultat[nom]=invités(d,nom,4096 if nom=="paire" else 384)
        else:
            raise ValueError(nom)
    if "paire" in résultat:
        exige("net4" in résultat and "paire" in résultat,"comparaison appariée obligatoire")
        for i in range(2):
            référence = résultat["net4"][i]["build"]
            exige(résultat["paire"][i]["build"]==référence,"mêmes entrées aux deux tailles")
    # Une seule table par profil après comparaison des décisions à chaque lancement.
    tables = {}
    for nom in ("net4","net3","paire"):
        for lancement in résultat.get(nom,[]):
            baux = lancement.pop("baux")
            exige(tables.setdefault(lancement["profil"],baux)==baux,"baux différents")
    résultat["par_profil"] = tables
    print(json.dumps(résultat,indent=2,sort_keys=True,ensure_ascii=False))
