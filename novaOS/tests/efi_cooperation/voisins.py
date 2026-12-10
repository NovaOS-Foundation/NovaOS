# SPDX-License-Identifier: MIT
"""Disques fictifs sous Q35 seulement. Deux campagnes séparées, aucun support hôte."""
import gzip
import hashlib
import json
import struct
import sys
import observation as obs
from observation import exige

S=obs.T+65536
CAS=(3,11,15)
def secteur(lba):
    return bytes((lba*19+j*7)&255 for j in range(512))

def disque(d,mode,preuve):
    p=d/"temoin.raw"
    with p.open("xb") as f:
        f.truncate(8<<20)
        for i in range(8,13):
            f.seek(i*512)
            f.write(secteur(i))
    preuve["temoin"]=hashlib.sha256(p.read_bytes()).hexdigest()
    # SATA exige un bloc inscriptible dans QEMU. Le calque temporaire est
    # jetable et le compteur d'écritures doit rester nul, même au démarrage.
    opt="readonly=on" if mode=="nvme" else "snapshot=on"
    return ["-drive",f"if=none,id=preuve,format=raw,{opt},file={p}"]+(
        ["-device","nvme,addr=06.0,drive=preuve,serial=NOVALAB,msix_qsize=2,ioeventfd=off"]
        if mode=="nvme" else ["-device","ich9-ahci,addr=06.0,id=controleur",
                               "-device","ide-hd,drive=preuve,bus=controleur.0"])

def verifier(n,cas,mode,brut,extra):
    exige(mode in ("nvme","ahci") and cas in CAS,"profil")
    temoin=bytearray(brut)
    def mot(p,o,v):
        exige(int.from_bytes(p[o:o+8],"little")==v,"mot voisin "+hex(o))
        p[o:o+8]=bytes(8)
    exige(len(extra)==(8*4096 if n else 0),"taille")
    if n==1:
        exige(not any(extra),"pages initiales")
    if n>=2:
        for o,v in ((4864,S+1),(4872,769),(32816,0xe30001),(32824,0x40030)):
            mot(temoin,o,v)
        tables=bytearray(extra[:12288])
        mot(tables,0,S+4096+3)
        mot(tables,4096,S+8192+3)
        droits=(1,2,1,2,2) if mode=="nvme" else (3,2,1,0,2)
        for i,d in enumerate(droits):
            if d:
                mot(tables,8200+i*8,S+(3+i)*4096+d)
        exige(not any(tables),"traduction supplémentaire")
        attendu=secteur(8+min(n-3,4)) if n>=3 else bytes(512)
        exige(extra[28672:]==attendu+bytes(3584),"secteur ou débordement")
    obs.verifier(n,cas,bytes(temoin))

def topologie(bus):
    racine, = bus
    exige(racine["bus"] == 0, "segment du banc")
    return sorted([[d["slot"], d["function"], d["id"]["vendor"], d["id"]["device"],
                    sorted([[r["bar"], r["type"], r["address"], r["size"]] for r in d["regions"]])]
                   for d in racine["devices"]])

def compteurs(n,mode,etat):
    k=max(0,min(5,n-2))
    exige([etat[x] for x in ("rd_bytes","rd_operations","wr_bytes","wr_operations")]
          ==[512*k,k,0,0],"E/S du témoin")
    nv=mode=="nvme"
    pci=etat["pci"]
    exige(len({(d[0],d[1]) for d in pci})==len(pci),"fonction ambiguë")
    disque,=[d for d in pci if d[:2]==[6,0]]
    exige(disque[2:4]==([0x1b36,16] if nv else [0x8086,0x2922]),"identité")
    cible,=[r for r in disque[4] if r[0]==(0 if nv else 5)]
    _,type_,base,taille=cible
    exige(type_=="memory" and taille==(16384 if nv else 4096) and base%taille==0
          and (0xc000000000<=base<0xd000000000 if nv else 0x80000000<=base<0xfec00000),"BAR")
    for d in pci:
        for r in d[4]:
            if r is not cible and r[1]=="memory" and r[2]>=0:
                exige(r[2]+r[3]<=base or base+taille<=r[2],"recouvrement du BAR")
    return base

def observer(d,cmd,lire,n,cas,mode,brut):
    extra=lire(S,32768) if n else b""
    stats,=[x["stats"] for x in cmd("query-blockstats") if x.get("device")=="preuve"]
    etat={k:stats[k] for k in ("rd_bytes","rd_operations","wr_bytes","wr_operations")}
    etat["pci"]=topologie(cmd("query-pci"))
    nom=obs.POINTS[n]
    (d/(nom+".voisin")).write_bytes(gzip.compress(extra,mtime=0))
    (d/(nom+".json")).write_text(json.dumps(etat,sort_keys=True)+"\n")
    compteurs(n,mode,etat)
    verifier(n,cas,mode,brut,extra)

if __name__=="__main__":
    import garde,retrait
    mode,action=sys.argv[1:]
    exige(mode in ("nvme","ahci"),"profil")
    out=retrait.OUT
    if action=="construire":
        retrait.construire((CAS,garde.compacter),mode)
    else:
        import laboratoire
        exige(action in ("essai","executer","matrice"),"action")
        t=json.loads((out/(mode+".json")).read_bytes())
        grande=action=="matrice"
        profils=[3]*5 if grande else (CAS[:1] if action=="essai" else CAS)
        tailles=[4096,16384,32768,65536,131072] if grande else [384]*len(profils)
        images=[(out/f"{mode}-{i}.efi",t["images"][str(i)]["pe"]) for i in profils]
        laboratoire.campagne(out/(mode+"-"+action),images,tailles,vtd=True)
