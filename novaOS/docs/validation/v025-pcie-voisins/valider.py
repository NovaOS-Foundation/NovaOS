# SPDX-License-Identifier: MIT
"""Relecture hors ligne, avec les oracles MIT v025-garde-efi conservés à leur révision."""
import re
import runpy
import gzip
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"v025-garde-efi"))
import valider_garde as ancien
from valider_garde import exiger, lire, refus, sha, obs
import voisins

REV = "e89ef91503931986d03906e2045df8303ca08f7e"
KERNEL = "84d2358114c27cb2eb837b38c79ab23c5e453fb8"


def files(n, nv, extra):
    """Reconstruire les quatre pages de commandes et de résultats sans le code invité."""
    if not n:
        return
    attendu = bytearray(16384)
    k = max(0, min(5, n-2))

    def mots(i, *v):
        struct.pack_into("<"+"I"*len(v), attendu, 4*i, *v)

    def paire(q, i, op, ns, page, a, b):
        p = 2048*q+16*i
        mots(p, op | ((i+1)<<16), ns)
        mots(p+6, page)
        mots(p+10, a, b)
        mots(2048*q+1024+4*i+2, (q<<16)+i+1, 65536+i+1)

    if nv and k:
        paire(0, 0, 5, 0, 16384, 0x70001, 3)
        paire(0, 1, 1, 0, 12288, 0x70001, 0x10001)
        for i in range(k):
            paire(1, i, 2, 1, 20480, 8+i, 0)
    elif k:
        mots(0, 0x10005, 512, 12288)
        mots(1040, 0x504034, 0x40000000+8+k)
        mots(2048, 0x258027, 0x40000000+7+k, 0, 1)
        mots(2080, 20480, 0, 0, 511)
    exiger(extra[12288:28672] == attendu, "descripteurs ou complétions")


def stockage(nv):
    vus = set()
    irq = ["vtd_ir_remap_msi_req addr 0xfee00078 data 0x0",
           "vtd_ir_irte_get index 3 low 0x40030 high 0xe30001",
           "vtd_ir_remap index 3 trigger 0 vector 227 deliver 0 dest 0x0 mode 0",
           "vtd_ir_remap_type MSI",
           "vtd_ir_remap_msi (addr 0xfee00078, data 0x0) -> (addr 0xfee00000, data 0x40e3)"]

    def dma(*adresses):
        r = []
        for adresse in adresses:
            p = adresse//4096
            gpa = 0x6032000 + 4096*p
            droit = ((1,2,1,2,2) if nv else (3,2,1,0,2))[p-1]
            action = "hit"
            if p not in vus:
                action = "update"
                t = "hit" if vus else "update"
                gen = "2" if vus else "0 -> gen 2"
                r.append(f"vtd_iotlb_cc_{t} IOTLB context {t} bus 0x0 devfn 0x30 "
                         f"high 0x301 low 0x6030001 gen {gen}")
                vus.add(p)
            r.extend([f"vtd_iotlb_page_{action} IOTLB page {action} sid 0x30 "
                      f"iova {adresse:#x} slpte {gpa+droit:#x} domain 0x3",
                      f"vtd_dmar_translate dev 00:06.00 iova {4096*p:#x} -> gpa {gpa:#x} mask 0xfff"])
        return r

    yield (dma(4096,8192)+irq+dma(4160,8208)+irq if nv else dma(8192,4096))
    for i in range(5):
        yield (dma(12288+64*i,20480,16384+16*i) if nv else dma(12288,12416,20480))+irq


def moteur(lignes, cas, nv):
    # Consommer uniquement les six blocs exacts à leur place dans le flux complet.
    # Le lecteur antérieur exige ensuite toutes les invalidations et les deux EDU.
    q = [f"vtd_reg_read addr {o:#x} size {n:#x}" for o,n in obs.REG]
    pair = "vtd_ir_remap_msi (addr 0xfee00058, data 0x0) -> (addr 0xfee00000, data 0x40e2)"
    bornes = [(i+len(q)) for i in range(len(lignes)) if lignes[i:i+len(q)] == q]
    exiger(len(bornes)==10, "bornes QMP")
    positions = [bornes[2]]+[i+1 for i,s in enumerate(lignes) if s==pair]
    reste = list(lignes)
    for i,bloc in reversed(list(zip(positions,stockage(nv),strict=True))):
        # Les lectures isolées de registres VT-d restent soumises au lecteur historique.
        while i<len(reste) and reste[i].startswith("vtd_reg_read ") and reste[i:i+len(q)]!=q:
            i += 1
        exiger(reste[i:i+len(bloc)]==bloc, f"DMA ou IRQ du stockage à {i}")
        del reste[i:i+len(bloc)]
    ancien.moteur(reste, cas)


def journal(cas, image, nv, base, efi, serie):
    ident = "101b36" if nv else "29228086"
    classe = "10802" if nv else "10601"
    bas = (base & 0xffffffff) | (4 if nv else 0)
    lignes = iter(efi)
    reste = []

    def prendre():
        s = next(lignes, None)
        exiger(s is not None, "trace incomplète")
        return s

    def egal(s):
        exiger(prendre()==s, s)

    for s in lignes:
        reste.append(s)
        if s=="PCI 5 11e81234":
            egal("PCI 6 "+ident)
        elif s=="PCI 31 29188086":
            egal(f"DISQUE PCI {ident} {classe} {bas:x} 100007")
            egal(f"DISQUE BAR {base:x}")
            ouverture = prendre()
            match = re.fullmatch(r"OPEN 20 \[\(([1-9][0-9]*), 0, 1, 7\)\]", ouverture)
            exiger(match is not None, "ouverture absente ou gestion préalable")
            agent = int(match[1])
            egal("DISQUE INITIAL "+("0 0" if nv else "80000000 6"))
            egal(f"OPEN 21 [({agent}, 0, 1, 7)]")
            egal(f"DISQUE PREPARE {int(nv)}")
        elif s=="BORNE_VTD 2":
            if nv:
                egal("DISQUE CQ 0 1 1")
                egal("DISQUE CQ 0 2 2")
            egal(f"DISQUE OUVERT {2*nv}")
        elif s.startswith("EDU 1 "):
            i = int(s.split()[2])
            if nv:
                egal(f"DISQUE CQ 1 {i+1} {i+3}")
            egal(f"DISQUE LU {i} {8+i} {i+1+2*nv} 1")
        elif s=="BORNE_VTD 7":
            egal(f"DISQUE PARQUE {5+2*nv}")
    normal = [s for s in serie if not s.startswith("VOISIN ")]
    r = ancien.rapprocher(cas,image,reste,normal)
    i = next(i for i,s in enumerate(normal) if s.startswith("GARDE REG "))
    attendu = normal[:i]+["VOISIN PCI_PARQUE 1",normal[i]]
    if cas!=15:
        attendu.append("VOISIN TABLES_SECTEUR 1")
    exiger(serie==attendu+normal[i+1:], "relecture autonome")
    return r

def lecture(d, cas, mode, image, efi, serie):
    nv = mode=="nvme"
    exiger((d/"qemu.log").read_bytes()==b"", "diagnostic QEMU")
    brut = (d/"unite.log").read_bytes()
    lignes = brut.decode("ascii").splitlines()
    moteur(lignes,cas,nv)
    j = lignes.index("vtd_ir_irte_get index 3 low 0x40030 high 0xe30001")
    neg = refus(lambda: moteur(lignes[:j]+lignes[j+1:],cas,nv))
    neg += refus(lambda: moteur(lignes[:j]+["vtd_dmar_enable enable 0"]+lignes[j:],cas,nv))
    pci = None
    photos = {}
    for n,nom in enumerate(obs.POINTS):
        p = gzip.decompress((d/(nom+".gz")).read_bytes())
        q = gzip.decompress((d/(nom+".voisin")).read_bytes())
        etat = lire(d/(nom+".json"))
        base = voisins.compteurs(n,mode,etat)
        if pci is None:
            pci = etat["pci"]
        exiger(pci==etat["pci"], "topologie mouvante")
        voisins.verifier(n,cas,mode,p,q)
        files(n,nv,q)
        photos[nom] = [sha(p),sha(q),sha((d/(nom+".json")).read_bytes())]
        neg += refus(lambda: voisins.compteurs(n,mode,dict(etat,wr_operations=1)))
        if n>=2:
            def altere(offset, premier):
                a,b = bytearray(p),bytearray(q)
                (a if premier else b)[offset] ^= 1
                voisins.verifier(n,cas,mode,a,b)
                files(n,nv,b)
            for i in [4864,4872,32816,32824]:
                neg += refus(lambda: altere(i,True))
            for i in [8208,8256,12288,16384,28672]:
                neg += refus(lambda: altere(i,False))
    # Contre-épreuves sur copies. Détecter un BAR concurrent et un changement
    # de fonction, y compris si le périphérique initial reste présent.
    import copy
    conflit = copy.deepcopy(etat)
    edu, = [d for d in conflit["pci"] if d[:2]==[4,0]]
    edu[4][0][2] = base
    neg += refus(lambda: voisins.compteurs(9,mode,conflit))
    neg += refus(lambda: voisins.compteurs(9,mode,dict(etat,pci=pci+pci)))
    def relire(bar=base,e=efi,s=serie):
        return journal(cas,image,nv,bar,e,s)
    r = relire()
    neg += refus(lambda: relire(base & 0xffffffff if nv else base+4096))
    neg += refus(lambda: relire(e=[s.replace(", 0, 1, 7)",", 0, 16, 7)") for s in efi]))
    neg += refus(lambda: relire(s=[s.replace("RETENU","RESTITUE") for s in serie]))
    for i,s in enumerate(efi):
        if s.startswith(("DISQUE ","OPEN 2","STOP ","QI ")):
            neg += refus(lambda: relire(e=efi[:i]+efi[i+1:]))
    for i in range(len(serie)):
        neg += refus(lambda: relire(s=serie[:i]+serie[i+1:]))
    return dict(**r,bar=hex(base),lectures=5,ecritures=0,irq=7 if nv else 5,
                unite=sha(brut),observations=photos,refus_hors_ligne=neg)


def campagne(a,nom,plan):
    mode = nom.split("-")[0]
    b = lire(a/(mode+".json"))
    recu = a/"tech.json"
    t = lire(recu)
    exiger(t["novaKernel"]["commit"]==KERNEL and
           t["novaDrivers"]["commit"]=="a2e6093b33826036e8c3f98362233be273d988d0","fournisseurs")
    exiger(b["revision"]==t["novaOS"]==REV and
           b["receipt"]==sha(recu.read_bytes()), "assemblage")
    ctrl = lire(a/nom/"controle.json")
    ref = lire(a/"garde/controle.json")
    avant = ctrl["original"]
    bases = ref["final"]["bases"]
    exiger(ctrl["verrou"]["liberation"] and ctrl["retrait_sous_verrou"] and
           avant==ctrl["original_final"]==ref["original"] and ctrl["code"]==ref["code"]
           and {"PK","KEK","db","dbx"}<=bases.keys(),"magasin")
    init = {"certdb":"04000000","VendorKeysNv":"01"}
    resultats = []
    for i,((cas,mio),p) in enumerate(zip(plan,ctrl["passages"],strict=True)):
        d = a/nom/str(i)
        raw = (d/"trace").read_bytes()
        uart = (d/"serie.log").read_bytes()
        image = b["images"][str(cas)]["image" if mode=="double" else "pe"]
        cmd = p["commande"]
        exiger(p["profil"]==str(i) and p["sortie"]==33 and p["trace"]==sha(raw)
               and p["image"]==image and cmd[cmd.index("-m")+1]==str(mio)
               and cmd[cmd.index("-nic")+1]=="none","profil")
        exiger(p["avant"]["fichier"]==avant and p["avant"]["bases"]==bases==p["apres"]["bases"]
               and p["avant"]["exceptions"]==(init if i else {}) and p["apres"]["exceptions"]==init,
               "variables")
        avant = p["apres"]["fichier"]
        efi = raw.decode("ascii").splitlines()
        serie = [s for s in uart.decode("ascii").splitlines()
                 if s.startswith(("RETRAIT ","GARDE ","VOISIN "))]
        if mode=="double":
            exiger(any("id=esp,format=raw,readonly=on" in x for x in cmd), "support RAM historique")
            oracle = runpy.run_path(str(HERE.parent/"v025-retrait-efi/verifier.py"))
            r = oracle["rapprocher"](cas,b["double"],efi,serie)
            resultats.append(dict(**r,mio=mio,image=image,trace=sha(raw),serie=sha(uart)))
            continue
        exiger(cmd[cmd.index("-machine")+1]=="q35,accel=tcg,smm=on,sata=off" and
               cmd[cmd.index("-smp")+1]=="1" and cmd[cmd.index("-cpu")+1]=="max,-x2apic",
               "machine")
        exiger(Path(cmd[cmd.index("-kernel")+1]).name==f"{mode}-{cas}.efi" and
               [x for x in cmd if x.startswith(("intel-iommu","edu,"))]==
               ["intel-iommu,intremap=on,eim=off","edu,addr=04.0","edu,addr=05.0"],"VT-d")
        if mode=="garde":
            r = ancien.lecture(d,cas,b["double"],efi,serie)
        else:
            nv = mode=="nvme"
            arg, = [s for s in cmd if s.startswith("if=none,id=preuve,")]
            exiger(("readonly=on" if nv else "snapshot=on") in arg and
                   ("nvme,addr=06.0,drive=preuve,serial=NOVALAB,msix_qsize=2,ioeventfd=off"
                    if nv else "ich9-ahci,addr=06.0,id=controleur") in cmd and
                   (nv or "ide-hd,drive=preuve,bus=controleur.0" in cmd),"disque")
            exiger(p["temoin"]=="f47626568c2051ee74999fb37869022c6cc0d9bf4cb8fb10cce5f76d54894bba",
                   "contenu initial")
            r = lecture(d,cas,mode,b["double"],efi,serie)
        resultats.append(dict(**r,mio=mio,image=image,trace=sha(raw),serie=sha(uart)))
    exiger(avant==ctrl["final"]["fichier"],"fin de chaîne")
    return resultats


if __name__=="__main__":
    a = Path(sys.argv[1])
    plans = {"garde":[(i,384) for i in (3,0,1,11,4,13,15)]}
    plans["double"] = [(i,384) for i in range(15)]
    for mode in ("nvme","ahci"):
        plans[mode+"-executer"] = [(i,384) for i in (3,11,15)]
        plans[mode+"-matrice"] = [(3,n) for n in (4096,16384,32768,65536,131072)]
    print(json.dumps(dict(revision=REV,kernel=KERNEL,
                          campagnes={n:campagne(a,n,p) for n,p in plans.items()}),
                     indent=2,sort_keys=True))
