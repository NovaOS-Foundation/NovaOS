# SPDX-License-Identifier: MIT
"""Relire hors ligne sans amorcer. Échec fermé, y compris si un témoin manque."""
import gzip
import json
from pathlib import Path
import struct
import sys

ICI = Path(__file__).resolve().parent
sys.path.insert(0,str(ICI.parent/"v025-pcie-voisins"))
import valider as precedent
from valider import obs, voisins, lire, exiger, sha, refus
import suite

REV = "c35e55964afb4134a7911ac7976cf64718d09d21"
KERNEL = "8f20c7d3343b677b14e77ed3fcb4fbda40269d5c"
VERDICTS = dict(n="Lu", e="Erreur", m="IrqAbsente", d="Delai", s="Interrompu", c="Contenu")
QMP = [f"vtd_reg_read addr {o:#x} size {n:#x}" for o,n in obs.REG]


def image_disque(cas, autre):
    p = bytearray(8<<20)
    for i in ((0,12,13,14,16383) if autre else (*range(8,16),16383)):
        if autre or i in (15,16383):
            v = sha(f"volume réservé {i+100*autre}".encode())
            data = bytes.fromhex(v)*16
        else:
            data = bytes((19*i+7*j)%256 for j in range(512))
            if i==14 and cas=="c":
                data = data[:-1]+bytes([data[-1]^1])
        p[i*512:(i+1)*512] = data
    return sha(p)


def compteur(stats, n, invalides=0):
    exiger(stats["invalid_rd_operations"]==invalides,"lectures hors plage")
    for k in ("unmap_operations","unmap_bytes","zone_append_operations","zone_append_bytes",
              *(x for x in stats if x.startswith(("failed_","invalid_")))):
        exiger(stats[k]==(invalides if k=="invalid_rd_operations" else 0),"commande supplémentaire ou échec backend")
    for k,v in dict(rd_operations=n, rd_bytes=512*n, wr_bytes=0, wr_operations=0,
                    flush_operations=0).items():
        exiger(stats[k]==v, f"{k} {stats[k]} au lieu de {v}")


def donnees(extra, fin, cas):
    b = bytearray(4096)
    b[:512] = voisins.secteur(12)
    b[512:1024] = voisins.secteur(13)
    b[1024:1536] = bytes([165])*512
    if fin and cas!="e":
        b[1024:1536] = voisins.secteur(14)
        if cas=="c":
            b[1535] ^= 1
    exiger(extra[28672:]==b, "secteurs 12, 13, 14 ou reste de page")


def origine(d, mode, numero, image):
    nv = mode=="nvme"
    lignes=(d/"unite.log").read_text().splitlines()
    bornes=[i+len(QMP) for i in range(len(lignes)) if lignes[i:i+len(QMP)]==QMP]
    exiger(len(bornes)==(13 if numero==3 else 10),"bornes VT-d")
    exiger(lignes[bornes[-1]:]==(GARDE if numero==3 else []),"fin moteur")
    precedent.moteur(lignes[:bornes[9]],numero,nv)
    serie=[s for s in (d/"serie.log").read_text().splitlines()
           if s.startswith(("RETRAIT ","GARDE ","VOISIN ","SUITE "))]
    i=next(i for i,s in enumerate(serie) if s.startswith("RETRAIT NVS2 "))+1
    efi=(d/"trace").read_text().splitlines()
    topo=None
    for n,nom in enumerate(obs.POINTS):
        p,q,etat=photo(d,nom)
        base=voisins.compteurs(n,mode,lire(d/(nom+".json")))
        if topo is None:
            topo=etat["pci"]
        exiger(topo==etat["pci"]==lire(d/(nom+".json"))["pci"],"topologie EFI")
        compteur(etat["stats"],min(5,max(0,n-2)))
        compteur(etat["reserve"],0)
        voisins.verifier(n,numero,mode,p,q)
        precedent.files(n,nv,q)
    precedent.journal(numero,image,nv,base,efi,serie[:i])
    if numero==3:
        initial=next(s for s in serie[:i] if s.startswith("GARDE REG "))
        exiger(all(s==initial for s in serie[i:] if s.startswith("GARDE REG ")),"registres noyau")
    return serie[i:], [lignes[x:y-len(QMP)] for x,y in zip(bornes[9:],bornes[10:])]


def photo(d,nom):
    return (gzip.decompress((d/(nom+".gz")).read_bytes()),
            gzip.decompress((d/(nom+".voisin")).read_bytes()), lire(d/(nom+".bloc")))


def voisin(initial,actuel):
    p,q,e=initial
    a,b,f=actuel
    exiger(p==a and q[:12288]==b[:12288],"unité, tables, IRQ, invalidations ou prêt")
    exiger(e["edu"]==f["edu"] and e["pci"]==f["pci"],"EDU ou topologie")
    compteur(f["reserve"],0)


def fichier(a,mode,action):
    nom="suite_"+mode
    build=lire(a/(nom+".json"))
    recu=a/"tech.json"
    t=lire(recu)
    exiger(t["novaKernel"]["commit"]==KERNEL and
           t["novaDrivers"]["commit"]=="b45d81074acc65425c54c52d57370d24b0d0ab0e" and
           t["novaNet"]["commit"]=="2ec802c3eac30bafda509eaa32a383b2714567de","fournisseurs")
    exiger(build["revision"]==t["novaOS"]==REV and build["receipt"]==sha(recu.read_bytes()),"assemblage")
    racine=a/(nom+"-"+action)
    c=lire(racine/"controle.json")
    exiger(c["verrou"]["liberation"] and c["retrait_sous_verrou"] and c["original"]==c["original_final"],"retrait")
    bases=c["final"]["bases"]
    exiger({"PK","KEK","db","dbx"}<=bases.keys(),"bases")
    init={"certdb":"04000000","VendorKeysNv":"01"}
    avant=c["original"]
    resultats=[]
    for i,((numero,cas,mio),p) in enumerate(zip(suite.plan(action),c["passages"],strict=True)):
        d=racine/str(i)
        cmd=p["commande"]
        exiger(p["avant"]["fichier"]==avant and p["avant"]["bases"]==bases==p["apres"]["bases"]
               and p["avant"]["exceptions"]==(init if i else {}) and p["apres"]["exceptions"]==init,"variables")
        avant=p["apres"]["fichier"]
        exiger(p["profil"]==str(i) and p["sortie"]==33 and p["suite"]==cas and
               p["trace"]==sha((d/"trace").read_bytes()) and not (d/"qemu.log").read_bytes(),"sortie")
        exiger(p["image"]==build["images"][str(numero)]["pe"] and
               Path(cmd[cmd.index("-kernel")+1]).name==f"{nom}-{numero}.efi","PE")
        for opt,val in [("-m",str(mio)),("-nic","none"),("-smp","1"),("-cpu","max,-x2apic"),
                        ("-machine","q35,accel=tcg,smm=on,sata=off")]:
            exiger(cmd.count(opt)==1 and cmd[cmd.index(opt)+1]==val,"profil "+opt)
        exiger("intel-iommu,intremap=on,eim=off" in cmd and
               p["temoin"]==image_disque(cas,False) and p["reserve"]==image_disque(cas,True),"supports")
        exiger([cmd[j+1] for j,x in enumerate(cmd) if x=="-device"]==[
            "intel-iommu,intremap=on,eim=off","edu,addr=04.0","edu,addr=05.0",
            "isa-serial,iobase=0x5e0,irq=3,chardev=borne",
            *(["nvme,id=controleur,addr=06.0,serial=NOVALAB,msix_qsize=2,ioeventfd=off",
               "nvme-ns,drive=preuve,bus=controleur,nsid=1","nvme-ns,drive=reserve,bus=controleur,nsid=2"]
              if mode=="nvme" else ["ich9-ahci,addr=06.0,id=controleur","ide-hd,drive=preuve,bus=controleur.0",
                                    "ide-hd,drive=reserve,bus=controleur.1"]),
            "isa-debug-exit,iobase=0xf4,iosize=4"],"périphériques")
        disques=[cmd[j+1] for j,x in enumerate(cmd) if x=="-drive"]
        opt="readonly=on" if mode=="nvme" else "snapshot=on"
        exiger(len(disques)==4 and all(s.startswith(f"if=none,id={ident},format=raw,{opt},file=")
               and s.endswith("/"+nom+".raw") for s,(ident,nom) in
               zip(disques[2:],(("preuve","temoin"),("reserve","reserve")),strict=True)),"volumes")
        serie,flux=origine(d,mode,numero,build["double"])
        if numero==3:
            r=autonome(d,mode=="nvme",cas,serie,flux)
        else:
            exiger(not serie and not flux and not (d/"relais.bloc").exists(),"reprise malgré refus EFI")
            r=dict(verdict="refus EFI",lectures_acceptees=0)
        resultats.append(dict(mode=mode,efi=numero,cas=cas,mio=mio,**r))
    exiger(avant==c["final"]["fichier"],"chaîne")
    return resultats

# Deux lectures stables des registres VT-d puis deux lectures de l'origine.
GARDE = ([QMP[7]]+QMP[:7])*2 + (["vtd_reg_read addr 0x0 size 0x4"]+
                                [QMP[i] for i in (0,1,3,7)])*2
IRQ = ["vtd_ir_remap_msi_req addr 0xfee00078 data 0x0",
       "vtd_ir_irte_get index 3 low 0x40030 high 0xe30001",
       "vtd_ir_remap index 3 trigger 0 vector 227 deliver 0 dest 0x0 mode 0",
       "vtd_ir_remap_type MSI",
       "vtd_ir_remap_msi (addr 0xfee00078, data 0x0) -> (addr 0xfee00000, data 0x40e3)"]


def moteur(nv,cas,flux):
    def dma(*adresses):
        r=[]
        for a in adresses:
            i=a//4096
            g=0x6032000+4096*i
            dr=((1,2,1,2,2) if nv else (3,2,1,0,2))[i-1]
            r += [f"vtd_iotlb_page_hit IOTLB page hit sid 0x30 iova {a:#x} slpte {g+dr:#x} domain 0x3",
                  f"vtd_dmar_translate dev 00:06.00 iova {4096*i:#x} -> gpa {g:#x} mask 0xfff"]
        return r
    if nv:
        debut = (dma(4096,8192)+IRQ+dma(4160,8208)+IRQ+dma(12288,0x5200,16384)+IRQ)
        fin = dma(12352)
        if cas!="e":
            fin += dma(0x5400)
        if cas!="d":
            fin += dma(16400)
    else:
        debut = dma(8192,4096,12288,12416,0x5200)+IRQ
        fin = dma(12288,12416)
        if cas!="e":
            fin += dma(0x5400)
    if cas not in ("m","d"):
        fin += IRQ
    # Sur erreur ATA le modèle peut annoncer deux remappages. Les compter
    # séparément. Chaque groupe doit être complet et identique, à sa place.
    if not nv and cas=="e" and flux[-1]==GARDE+fin+IRQ+GARDE:
        fin += IRQ
    exiger(flux==[[],GARDE+debut,GARDE+fin+GARDE],"chronologie DMA/IRQ et gardes")
    return (debut+fin).count(IRQ[0])


def files(nv,cas,fin,q):
    b=bytearray(16384)
    def mots(i,*v):
        struct.pack_into("<"+"I"*len(v),b,i*4,*v)
    err=fin and cas=="e"
    lba=16384 if err else 13+fin
    if nv:
        for i in range(2):
            mots(i*16,((513+i)<<16)|(5,1)[i])
            mots(i*16+6,16384-4096*i)
            mots(i*16+10,0x70001,(3,0x10001)[i])
            mots(1026+4*i,i+1,0x10201+i)
        for i in range(1+fin):
            mots(2048+16*i,((513+i)<<16)|2,1)
            mots(2054+16*i,0x5200+512*i)
            mots(2058+16*i,13 if not i else lba)
            if not (i and cas=="d"):
                mots(3074+4*i,65537+i,0x81010202 if i and err else 0x10201+i)
    else:
        mots(0,0x10005,0 if err else 512,12288)
        mots(1040,0x4414034 if err else 0x504034,0x40000000+lba+int(not err))
        mots(1043,int(err))
        mots(2048,0x258027,0x40000000+lba,0,1)
        mots(2080,0x5200+512*fin,0,0,511)
    exiger(q[12288:28672]==b,"file, FIS, statut ou attribution de commande")


def registres(nv,cas,n):
    ferme=n==10 or (n==12 and cas=="n")
    if nv:
        return [0 if ferme else 0x460001,0 if ferme else (2 if n==12 and cas=="d" else 1),
                0x70007,4096,0,8192,0]
    erreur=n==12 and cas=="e"
    cause=0x40000000 if erreur else int(n==12 and cas in ("m","s","d"))
    return [0x80000000 if ferme else 0x80000002,0,4096,8192,cause,
            0x40000001 if n==11 else 0,6 if ferme else 0xc017,
            1089 if erreur else 80,0,0,int(erreur)]


def journal(nv,cas,s,remappages):
    premier=1+2*nv
    dernier=premier+int(cas not in ("m","d"))
    garde=s[:2]
    exiger(len(garde)==2 and garde[0].startswith("GARDE REG ") and garde[1]=="VOISIN TABLES_SECTEUR 1",
           "garde du noyau")
    a=list(garde)
    if nv:
        a+=["SUITE EMET admin=1 i=0 lba=0","SUITE ETAT 10201 IRQ 1",
            "SUITE EMET admin=1 i=1 lba=0","SUITE ETAT 10202 IRQ 2"]
    a+=["SUITE EMET admin=0 i=0 lba=13",f"SUITE ETAT {10201 if nv else 1} IRQ {premier}",
        f"SUITE PREMIERE Lu IRQ {premier}"]+garde
    a+=[f"SUITE EMET admin=0 i=1 lba={16384 if cas=='e' else 14}"]
    etat=("81010202" if nv else "40000000") if cas=="e" else ("10202" if nv else "1")
    if cas!="s":
        a+=[f"SUITE ETAT {'0' if cas=='d' else etat} IRQ {dernier}"]
    mot="a5a5a5a5" if cas=="e" else "1f18110a"
    if cas in ("m","d"):
        a+=[f"SUITE ECHEANCE registre={int(nv or cas=='d')} debut={mot if cas=='m' else 'a5a5a5a5'}"]
    statut="PARQUE" if cas=="n" else "QUARANTAINE"
    a+=garde+[f"SUITE SERIE tentatives={premier+1} validees={premier+int(cas=='n')} parque={int(cas=='n')}"]
    a+=[f"SUITE FIN {VERDICTS[cas]} IRQ {dernier} {statut} DID3 RETENU LIBERE=0"]+garde
    regs=registres(nv,cas,12)
    ctrl=regs[1 if nv else 4]
    file=("0" if cas=="d" else etat) if nv else str(regs[-1])
    a+=[f"SUITE GEL pci=402 etat={ctrl:x} file={file} debut={mot} irq={dernier} libere=0"]
    exiger(s==a and dernier<=remappages,"journal autonome "+cas)
    return dernier


def autonome(d,nv,cas,serie,flux):
    initial=photo(d,"noyau")
    remaps=moteur(nv,cas,flux)
    irq=journal(nv,cas,serie,remaps)
    neg=refus(lambda:moteur(nv,cas,[[],flux[1][:-1],flux[2]]))
    neg+=refus(lambda:moteur(nv,cas,[[],flux[1],IRQ+flux[2]]))
    neg+=refus(lambda:journal(nv,cas,serie[:-1],remaps))
    neg+=refus(lambda:journal(nv,cas,[s.replace("libere=0","libere=1") for s in serie],remaps))
    neg+=refus(lambda:journal(nv,cas,[s for s in serie if not s.startswith("SUITE SERIE ")],remaps))
    for n,nom in enumerate(suite.PLUS,10):
        p,q,etat=photo(d,nom)
        voisin(initial,(p,q,etat))
        exiger(etat["regs"]==registres(nv,cas,n),"état des moteurs")
        exiger(etat.get("limite_lecture")== (512 if n==10 and cas=="d" else None),"injection")
        erreur=int(n==12 and cas=="e")
        compteur(etat["stats"],n-5-erreur,erreur)
        for k in ("wr_operations","flush_operations","wr_bytes"):
            neg+=refus(lambda:compteur(dict(etat["reserve"],**{k:1}),0))
        def changer(x,i):
            v=bytearray(x)
            v[i]^=1
            return bytes(v)
        neg+=refus(lambda:voisin(initial,(changer(p,32816),q,etat)))
        neg+=refus(lambda:voisin(initial,(p,changer(q,8200),etat)))
        neg+=refus(lambda:voisin(initial,(p,q,dict(etat,edu=""))))
        if n==10:
            exiger(q==initial[1],"reprise avant lecture")
            continue
        fin=n==12
        files(nv,cas,fin,q)
        donnees(q,fin,cas)
        neg+=refus(lambda:files(nv,cas,fin,changer(q,12352 if nv else 12292)))
        if fin and cas=="d":
            # L'ancienne attente « délai donc tampon intact » a été contredite
            # par les deux moteurs. Exiger aussi la progression observée ensuite.
            neg+=refus(lambda:donnees(q[:29696]+bytes([165])*512+q[30208:],True,cas))
            neg+=refus(lambda:journal(nv,cas,[s.replace("debut=a5a5a5a5","debut=1f18110a") for s in serie],remaps))
        neg+=refus(lambda:donnees(changer(q,30207),fin,cas))
    return dict(verdict=VERDICTS[cas],lectures_acceptees=int(cas=="n")+1,irq=irq,remappages=remaps,
                libere=0,negatifs=neg)


if __name__=="__main__":
    a=Path(sys.argv[1])
    actions=sys.argv[2:] or ["campagne","matrice"]
    exiger(suite.plan("campagne")==[(3,c,384) for c in "nemdsc"]+[(11,"-",384),(15,"-",384)] and
           suite.plan("matrice")==[(3,"n",m) for m in (4096,16384,32768,65536,131072)],"plan")
    print(json.dumps([r for mode in ("nvme","ahci") for x in actions
                      for r in fichier(a,mode,x)],indent=2,ensure_ascii=False))
