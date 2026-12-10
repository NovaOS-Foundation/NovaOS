# SPDX-License-Identifier: MIT
"""Mesurer séparément identité de sources, segments chargeables et ELF complets."""
from pathlib import Path
import json
import sys
from temoins import V, REV, KERNEL, DRIVERS, NET, reçu, exige, sha

sys.path.insert(0,str(V/"v025-raccord-famille"))
from produits import elf


def positions(t,c):
    import struct
    a,b = t.read_bytes(),c.read_bytes()
    h,n = struct.unpack_from("<Q",a,32)[0],struct.unpack_from("<H",a,56)[0]
    segments = [struct.unpack_from("<IIQQQQQQ",a,h+56*i) for i in range(n)]
    exige(len(a)==len(b),"taille différente")
    lignes = {}
    inconnus = []
    for i in range(0,len(a),4):
        if a[i:i+4]==b[i:i+4]:
            continue
        adresse,taille,ligne,col = struct.unpack_from("<QQII",a,i-16)
        autre = int.from_bytes(b[i:i+4],"little")
        candidats = [off+adresse-v for typ,d,off,v,_,sz,_,_ in segments
                      if typ==1 and v<=adresse and adresse+taille<=v+sz and 0<taille<256]
        if len(candidats)!=1:
            inconnus.append(i)
            continue
        pos = candidats[0]
        nom = a[pos:pos+taille].decode()
        if not nom.endswith(".rs") or a[i-16:i]!=b[i-16:i] or a[i+4:i+8]!=b[i+4:i+8]:
            inconnus.append(i)
            continue
        lignes.setdefault(nom,[]).append([ligne,autre,col])
    return dict(positions=lignes,autres=inconnus)

def écart(t,c,b):
    r = positions(t,c)
    exige(not r["autres"],"autre différence binaire")
    for nom,lignes in r["positions"].items():
        exige(nom=="kernel/src/sched/process/ipc/mod.rs","autre source")
        x,y = [(b/d/"novaOS"/nom).read_text().splitlines() for d in ("base","candidat")]
        exige(all(i+6==j and x[i-1]==y[j-1] for i,j,_ in lignes),"autre déplacement")
    return sum(map(len,r["positions"].values()))


def comparaison(b):
    r = {}
    for nom in ("products/arm","products/x86","products/q35","products/modele.elf",
                "OS-build/passif/photo-decodeurs","OS-build/passif/live-admission-a8"):
        t,c = [b/n/nom for n in ("corrigeBuild","candidatBuild")]
        a,h = elf(t)
        x,k = elf(c)
        u,v = (t,c) if nom.endswith(".elf") else (t.with_suffix(".stripped"),c.with_suffix(".stripped"))
        r[nom] = dict(base=h,mesure=k,segments_identiques=a==x,
                      sans_symboles=[sha(u),sha(v)],positions_deplacees=écart(u,v,b),
                      segments_executables_identiques=[s for s in a[2] if s[0]&1]==[s for s in x[2] if s[0]&1])
    return r


def voisins(z,b):
    reçu(z/"voisins")
    résultat = {}
    for m in ("nvme","ahci"):
        t,c = [json.loads((z/n/f"suite_{m}.json").read_bytes()) for n in ("origine","voisins")]
        exige(t["revision"]=="b0077a6557794f903c1c1323864e31c6615c4744" and c["revision"]==REV,"versions")
        résultat[m] = [t["kernel"],c["kernel"]]
    for i,k in enumerate(("elf","sans_symboles","pilote_82574")):
        résultat[k] = [(z/n/"82574").read_text().splitlines()[i].split()[0] for n in ("origine","voisins")]
    racines=[b.with_name(b.name+s)/"OS-build" for s in ("-s-origine","-voisins")]
    for k,f in (("nvme","construction-suite_nvme/kernel"),("ahci","construction-suite_ahci/kernel"),
                ("sans_symboles","vtd-remise-materielle/kernel.strip")):
        t,c = [d/f for d in racines]
        exige([sha(t),sha(c)]==résultat[k],"noyau témoin")
        résultat[k+"_executables_identiques"] = ([s for s in elf(t)[0][2] if s[0]&1] ==
                                              [s for s in elf(c)[0][2] if s[0]&1])
    return résultat


if __name__=="__main__":
    b,z = map(Path,sys.argv[1:])
    print(json.dumps(dict(produits=comparaison(b),voisins=voisins(z,b)),indent=2,sort_keys=True))
