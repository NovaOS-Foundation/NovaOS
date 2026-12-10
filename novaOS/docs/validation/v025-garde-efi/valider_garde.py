# SPDX-License-Identifier: MIT
"""Graphe adapté du lecteur MIT v025-retrait-efi à d977e8d8.
Lire directement les deux sorties, les observations QMP et le moteur VT-d.
Le parcours négatif 15 doit échouer malgré des soldes RAM fermés.
"""
import ast
import hashlib
import json
from pathlib import Path
import gzip
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"tests/efi_cooperation"))
import observation as obs

PAGE = 0x06001000
ABSENT = 2**63 + 14
ERREUR = 2**63 + 7


def exiger(ok, raison):
    if not ok:
        raise ValueError(raison)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(items):
    d = dict(items)
    exiger(len(d) == len(items), "champ répété")
    return d


def lire(p):
    return json.loads(p.read_bytes(), object_pairs_hook=unique)


def rapprocher(cas, image, lignes, serie):
    # Aucun verdict du producteur ne sert d'oracle. Reconstituer les champs
    # à partir des ouvertures, de l'ordre des appels et de l'injection prévue.
    exiger(cas in (0,1,3,4,11,13,15), "cas VT-d inconnu")
    pos = 0

    def prendre():
        nonlocal pos
        exiger(pos < len(lignes), "trace écourtée")
        pos += 1
        return lignes[pos-1]

    def egal(x):
        lu = prendre()
        exiger(lu == x, f"cas {cas} ligne {pos}, attendu {x}, lu {lu}")

    def champ(nom):
        tag, sep, valeur = prendre().partition(" ")
        exiger(tag == nom and sep, nom)
        return valeur

    def tableau(texte):
        try:
            v = ast.literal_eval(texte)
        except (ValueError, SyntaxError) as err:
            raise ValueError("tableau") from err
        exiger(type(v) is list and repr(v) == texte, "tableau canonique")
        return v

    def binding():
        a, i, bas, haut, rappels = champ("BIND").split(" ", 4)
        a, i, bas, haut = map(int, (a, i, bas, haut))
        ptr = tableau(rappels)
        exiger(0 < bas < haut and len(set(ptr)) == len(ptr) == 3 and
               all(type(p) is int and bas <= p < haut for p in ptr), "rappels")
        return a, i, bas, haut, ptr

    def ouvertures(j):
        n, brut = champ("OPEN").split(" ", 1)
        v = tableau(brut)
        exiger(int(n) == j and len(v) <= 16, "protocole")
        for row in v:
            exiger(type(row) is tuple and len(row) == 4 and
                   all(type(x) is int and x >= 0 for x in row) and row[0] and row[3], "ouverture")
        exiger(v == sorted(v), "ordre")
        return v

    def disques():
        vus = {}
        while pos < len(lignes) and lignes[pos].startswith("BLOCK "):
            h = int(champ("BLOCK"))
            exiger(h > 0 and h not in vus, "Block I/O")
            vus[h] = ouvertures(9)
        exiger(len(vus) == 3, "inventaire bloc")
        return vus

    egal(f"DOUBLE {cas}")
    for ligne in ["SUPPORT RAM LECTURE_SEULE 3","PCI 0 29c08086","PCI 4 11e81234",
                  "PCI 5 11e81234","PCI 31 29188086","AVANT_GARDE 32 7","AVANT_GARDE 40 7",
                  "CAP 80d2008c222f0606 f00f4a 0","QI 1 64 4353","AVANT_ALLOCATION 3338665984",
                  "BORNE_VTD 0","BORNE_VTD 1","QI 2 128 4354",
                  "UNITE 0 3338665984 100794368 100827143 128 0","BORNE_VTD 2","PRET 17"]:
        egal(ligne)
    fin=176 if cas==15 else 192
    def unite(i):
        egal(f"UNITE {i} 3338665984 100794368 100827143 {128 if i<4 else fin} 0")
    def passage(i):
        unite(i)
        if i==0:
            egal("EDU 0 0 11719387271494345893 1")
        egal(f"EDU 1 {i} {0x5041495200000000+i} {i+1}")
        unite(i)
        egal(f"BORNE_VTD {3+i}")
    egal("IMAGE "+image)
    premier = binding()
    avant = ouvertures(0)
    second = binding()
    autre = ouvertures(1)
    c, n, e, x = map(int, champ("GRAPHE").split())
    a, b = premier[0], second[0]
    exiger(len({a,b,c,n,e,x}) == 6 and min(a,b,c,n,e,x) > 0, "identités")
    exiger(premier[1] == a and premier[1:] == second[1:], "image partagée")
    parent = [(a,c,16,1)]
    annexe = [(a,x,16,1)]
    exiger(avant == sorted(parent+[(a,e,8,1)]) and autre == sorted([(b,n,16,1),(b,e,8,1)])
           and ouvertures(3) == annexe, "enfant partagé")
    stock = disques()
    exiger(not stock.keys() & {a,b,c,n,e,x}, "voisin distinct")
    masque = 0
    perte = False
    demandes = 1
    generation = 17
    moment = 2 if cas == 3 else 3
    statut = ABSENT if cas == 1 else 0
    for i in range(4):
        passage(i)
        egal(f"BORNE {i} REPRISE_EFI {ABSENT} PAGE {PAGE} PERTE {int(perte)}")
        exiger(disques() == stock and ouvertures(1) == autre, "voisin ou autre binding")
        if not perte:
            masque |= 1 << i
        egal(f"RAM {i} Some((17, {PAGE})) Some((17, 65)) (2, 200704, 66) MASQUE {masque}")
        if i+1 == moment:
            egal(f"DIFFERE {moment} {PAGE} {generation}")
            egal("FREE_POOL_CPU 0")
        if i == 1:
            egal("STOP 1 0")
        if i == 2:
            egal(f"STOP 0 {ERREUR if cas == 1 else 0}")
            egal(f"DISCONNECT {statut}")
    exiger(binding() == premier and binding() == second, "bindings après Stop")
    cible, aux = ouvertures(0), ouvertures(3)
    exiger(cible == (avant if cas == 11 else parent if cas == 1 else [])
           and aux == (annexe if cas in (1,11) else []), "résidus")
    egal(f"QI 3 {fin} {0 if cas==15 else 4355}")
    passage(4)
    egal(f"APRES_SOLDE {ABSENT} {PAGE}")
    reste = len(cible)+len(aux)
    bloque = bool(statut or reste or perte or not demandes)
    dma, irq = int(bloque or cas == 4), int(bloque)
    solde = 0 if dma or irq else 17
    r = [0x32544552564f4e,2,17,a,b,a,c,n,e,PAGE,12,statut,reste,1,1,int(perte),
         demandes,demandes,dma,irq,dma,irq,solde,17,4,len(stock),1,generation,
         moment,int(bool(demandes)),masque,1]
    egal(f"DOSSIER {r}")
    egal("SHA "+sha(struct.pack("<32Q", *r)))
    if cas == 13:
        egal("INJECTION RAPPEL_APRES_SCELLEMENT")
    egal("RELAIS LIMINE")
    unite(5)
    egal("BORNE_VTD 8")
    exiger(pos == len(lignes), "suite EFI")
    ferme = cas in (0,3)
    decision = "FERME_RAM" if ferme else "QUARANTAINE"
    attendu = [f"RETRAIT LU {i} {r[4*i:4*i+4]}" for i in range(8)]
    reg=[0x87000000,obs.T,obs.T+36864,obs.T+32775,fin,fin,0]
    attendu.extend([f"GARDE REG {reg} {reg}",f"GARDE TABLES_ET_ACQUITS {int(cas!=15)}"])
    attendu.append(f"RETRAIT NVS2 EBS1 INTACT SHA=1 STABLE={int(cas!=13)} "
                   f"LOT=17 FIN={decision} RETENU SANS_LIVE")
    exiger(serie == attendu, "lecture autonome")
    return dict(cas=cas, decision=decision, residus=reste, dma_ram=dma, irq_ram=irq,
                attente=cas!=15, blocs=len(stock), fiche_liberee=bool(demandes), perte=perte)


def evenements(cas):
    e=[]
    def reg(off,n,x):
        e.append(f"vtd_reg_write addr {off:#x} size {n:#x} value {x:#x}")
    def qi(i):
        local=i==3
        manque=local and cas==15
        reg(0x88,8,64*i-16*manque)
        e.extend([f"vtd_inv_qi_tail write tail {4*i-manque}", "vtd_inv_qi_fetch "])
        def desc(n,x,y=0):
            j=("context-cache","iotlb","iec","wait").index(n)
            e.append(f"vtd_inv_qi_head read head {4*(i-1)+j}")
            e.append(f"vtd_inv_desc invalidate desc type {n} high {y:#x} low {x:#x}")
        desc("context-cache",0x10021 if local else 17)
        if local:
            e.append("vtd_inv_desc_cc_domain context invalidate domain 0x1")
        # QEMU élargit l'invalidation du cache de contextes à toute l'unité.
        e.append("vtd_inv_desc_cc_global context invalidate globally")
        desc("iotlb",0x100e2 if local else 0xd2)
        e.append("vtd_inv_desc_iotlb_domain iotlb invalidate whole domain 0x1" if local else
                 "vtd_inv_desc_iotlb_global iotlb invalidate global")
        desc("iec",0x100000014 if local else 4)
        e.append(f"vtd_inv_desc_iec granularity {int(local):#x} index {int(local):#x} mask 0x0")
        if not manque:
            addr=obs.T+40960+8*i
            val=4352+i
            desc("wait",(val<<32)|101,addr)
            e.append(f"vtd_inv_desc_wait_sw wait invalidate status write addr {addr:#x} data {val:#x}")
    def edu(i,premier):
        sid=32+8*i
        pa=PAGE+4096*i
        if premier:
            e.append(f"vtd_iotlb_cc_update IOTLB context update bus 0x0 devfn {sid:#x} high {257+256*i:#x} low {obs.T+8193+12288*i:#x} gen 0 -> gen 2")
            e.append(f"vtd_iotlb_page_update IOTLB page update sid {sid:#x} iova 0x1000 slpte {pa+1+2*i:#x} domain {1+i:#x}")
        for j in range(1+i):
            if not premier or j:
                e.append(f"vtd_iotlb_page_hit IOTLB page hit sid 0x28 iova {4096+256*j:#x} slpte 0x6002003 domain 0x2")
            e.append(f"vtd_dmar_translate dev 00:0{4+i}.00 iova 0x1000 -> gpa {pa:#x} mask 0xfff")
        addr=0xfee00038+32*i
        e.extend([f"vtd_ir_remap_msi_req addr {addr:#x} data 0x0",
                  f"vtd_ir_irte_get index {1+i} low {0x40000+sid:#x} high {0xe10001+(i<<16):#x}",
                  f"vtd_ir_remap index {1+i} trigger 0 vector {225+i} deliver 0 dest 0x0 mode 0",
                  "vtd_ir_remap_type MSI",
                  f"vtd_ir_remap_msi (addr {addr:#x}, data 0x0) -> (addr 0xfee00000, data {0x40e1+i:#x})"])
    reg(32,8,obs.T)
    reg(24,4,0x40000000)
    e.extend(["vtd_reg_write_gcmd status 0x0 value 0x40000000",
              "vtd_reg_dmar_root addr 0x6020000 scalable 0"])
    reg(144,8,obs.T+36864)
    reg(24,4,1<<26)
    e.extend(["vtd_reg_write_gcmd status 0x40000000 value 0x4000000",
              "vtd_inv_qi_enable enabled 1", "vtd_inv_qi_setup addr 0x6029000 size 256"])
    reg(184,8,obs.T+32775)
    reg(24,4,0x5000000)
    e.extend(["vtd_reg_write_gcmd status 0x44000000 value 0x5000000",
              "vtd_reg_ir_root addr 0x6028000 size 0x100"])
    qi(1)
    reg(24,4,0x86000000)
    e.append("vtd_reg_write_gcmd status 0x45000000 value 0x86000000")
    e.extend(["vtd_dmar_enable enable 1","vtd_ir_enable enable 1","QMP","QMP"])
    qi(2)
    e.append("QMP")
    edu(0,True)
    for i in range(5):
        if i==4:
            qi(3)
        edu(1,i==0)
        e.append("QMP")
    e.extend(["QMP","QMP"])
    return e


REV = "c757b9e95d428e989c7e7bedc89a1b60d43bad81"


def moteur(lignes, cas):
    # Le démarrage précède le périmètre revendiqué. La remise à zéro le sépare.
    debut = lignes.index("vtd_reset_exit ")
    exiger([s for s in lignes[:debut] if not s.startswith((
        "vtd_context_cache_reset ", "vtd_pasid_cache_reset ", "vtd_switch_address_space "
    ))] == ["vtd_ir_remap_msi_req addr 0xfee00000 data 0x0",
            "vtd_ir_remap_msi (addr 0xfee00000, data 0x0) -> (addr 0xfee00000, data 0x0)"],
            "préambule")
    lectures = [f"vtd_reg_read addr {o:#x} size {n:#x}" for o,n in obs.REG]
    secondaires = set("""vtd_context_cache_reset vtd_pasid_cache_reset vtd_switch_address_space
        vtd_ce_not_present vtd_reg_read""".split())
    attendus = evenements(cas)
    vus = []
    i = debut+1
    actif = False
    while i < len(lignes):
        s = lignes[i]
        if lignes[i:i+len(lectures)] == lectures:
            # Le PE lit GSTS pour attendre, vérifier puis journaliser avant QMP.
            # Au moins trois lectures doivent donc précéder la première série.
            if "QMP" not in vus:
                exiger(lignes[i-3:i]==lectures[:1]*3, "GSTS initial distinct")
            vus.append("QMP")
            i += len(lectures)
            continue
        if s == "vtd_dmar_enable enable 1":
            actif = True
        if actif and s.startswith("vtd_switch_address_space "):
            exiger(s.endswith("(iommu enabled=1)"), "perte de traduction")
        if s.split(" ",1)[0] not in secondaires:
            vus.append(s)
        i += 1
    for i,(lu,voulu) in enumerate(zip(vus,attendus,strict=True)):
        exiger(lu == voulu, f"unité {i} {lu!r} attendu {voulu!r}")
    return vus


def refus(f):
    try:
        f()
    except ValueError:
        return 1
    raise ValueError("altération admise")


def lecture(d, cas, image, efi, serie):
    r = rapprocher(cas,image,efi,serie)
    exiger((d/"qemu.log").read_bytes()==b"", "diagnostic QEMU inattendu")
    brut = (d/"unite.log").read_bytes()
    lignes = brut.decode("ascii").splitlines()
    vus = moteur(lignes,cas)
    critiques = set(vus)
    # Les lectures isolées du même registre par l’invité ne sont pas des bornes QMP.
    signature = [f"vtd_reg_read addr {o:#x} size {n:#x}" for o,n in obs.REG]
    bornes = {i for i in range(len(lignes)) if lignes[i:i+len(signature)] == signature}
    exiger(len(bornes)==len(obs.POINTS), "nombre de bornes")
    rejets = sum(refus(lambda: moteur(lignes[:i]+lignes[i+1:],cas))
                 for i,s in enumerate(lignes) if s in critiques or i in bornes)
    # Une désactivation transitoire, même suivie d’une restauration, invalide le parcours.
    j = min(bornes)
    rejets += refus(lambda: moteur(lignes[:j]+["vtd_dmar_enable enable 0",
                                             "vtd_dmar_enable enable 1"]+lignes[j:],cas))
    for j in range(len(efi)):
        rejets += refus(lambda: rapprocher(cas,image,efi[:j]+efi[j+1:],serie))
    for j in range(len(serie)):
        rejets += refus(lambda: rapprocher(cas,image,efi,serie[:j]+serie[j+1:]))
    photos = {}
    for n,nom in enumerate(obs.POINTS):
        x = gzip.decompress((d/(nom+".gz")).read_bytes())
        obs.verifier(n,cas,x)
        photos[nom] = sha(x)
        # Contextes, feuilles, vecteur, SID, WAIT, génération, état et contenu.
        for k in (0,4608,4736,16392,28680,32784,32808,40984,40985,45056,len(x)-1):
            y = bytearray(x)
            y[k] ^= 1
            rejets += refus(lambda: obs.verifier(n,cas,y))
    return dict(**r, unite=sha(brut), observations=photos, refus_hors_ligne=rejets)


def campagne(a,nom,plan):
    historique = nom=="double"
    if historique:
        import runpy
        ancien = runpy.run_path(str(HERE.parent/"v025-retrait-efi/verifier.py"))["rapprocher"]
    b = lire(a/("double.json" if historique else "garde.json"))
    recu = a/"tech.json"
    t = lire(recu)
    exiger(t["novaKernel"]["commit"]=="4e28428996139e07cd8da9f5fc9a58bcde0bdacb" and
           t["novaDrivers"]["commit"]=="a2e6093b33826036e8c3f98362233be273d988d0","fournisseurs")
    exiger(b["revision"] == t["novaOS"] == REV and
           b["receipt"] == sha(recu.read_bytes()), "assemblage")
    ctrl = lire(a/nom/"controle.json")
    ref = lire(a/"garde/controle.json")
    avant = ctrl["original"]
    bases = ref["final"]["bases"]
    exiger(ctrl["verrou"]["liberation"] and ctrl["retrait_sous_verrou"] and
           avant == ctrl["original_final"] == ref["original"] and ctrl["code"] == ref["code"]
           and {"PK","KEK","db","dbx"} <= bases.keys(), "magasin")
    init = {"certdb":"04000000","VendorKeysNv":"01"}
    resultats = []
    for i,((cas,mio),p) in enumerate(zip(plan,ctrl["passages"],strict=True)):
        d = a/nom/str(i)
        raw = (d/"trace").read_bytes()
        uart = (d/"serie.log").read_bytes()
        image = b["images"][str(cas)]["image" if historique else "pe"]
        cmd = p["commande"]
        exiger(p["profil"]==str(i) and p["sortie"]==33 and p["trace"]==sha(raw)
               and p["image"]==image and cmd[cmd.index("-m")+1]==str(mio)
               and cmd[cmd.index("-nic")+1]=="none","profil")
        exiger(p["avant"]["fichier"]==avant and p["avant"]["bases"]==bases==p["apres"]["bases"]
               and p["avant"]["exceptions"]==(init if i else {}) and p["apres"]["exceptions"]==init,
               "variables")
        avant = p["apres"]["fichier"]
        efi = raw.decode("ascii").splitlines()
        serie = [s for s in uart.decode("ascii").splitlines() if s.startswith(("RETRAIT ","GARDE "))]
        if historique:
            exiger(any("id=esp,format=raw,readonly=on" in x for x in cmd),"support")
            r = ancien(cas,b["double"],efi,serie)
        else:
            exiger(cmd[cmd.index("-machine")+1]=="q35,accel=tcg,smm=on,sata=off" and
                   cmd[cmd.index("-smp")+1]=="1" and cmd[cmd.index("-cpu")+1]=="max,-x2apic",
                   "machine")
            exiger(Path(cmd[cmd.index("-kernel")+1]).name==f"garde-{cas}.efi" and
                   [x for x in cmd if x.startswith(("intel-iommu","edu,"))]==
                   ["intel-iommu,intremap=on,eim=off","edu,addr=04.0","edu,addr=05.0"],"VT-d")
            r = lecture(d,cas,b["double"],efi,serie)
        resultats.append(dict(**r,mio=mio,image=image,trace=sha(raw),serie=sha(uart)))
    exiger(avant==ctrl["final"]["fichier"],"fin de chaîne")
    return resultats


if __name__=="__main__":
    a = Path(sys.argv[1])
    print(json.dumps(dict(revision=REV,
        garde=campagne(a,"garde",[(i,384) for i in (3,0,1,11,4,13,15)]),
        grande=campagne(a,"grande",[(3,n) for n in (4096,16384,32768,65536,131072)]),
        historique=campagne(a,"double",[(i,384) for i in range(15)])),indent=2,sort_keys=True))
